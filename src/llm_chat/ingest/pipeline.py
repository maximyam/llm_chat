"""Repeatable ingestion CLI with HTTP and Selenium fetching; no automatic approval."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid
import httpx
import yaml
from llm_chat.ingest.registry import candidates, load_registry
from llm_chat.ingest.fetch import fetch
from llm_chat.ingest.browser import fetch_browser, BlockedPage
from llm_chat.ingest.parse_html import parse_html
from llm_chat.ingest.chunk import chunks
from llm_chat.schemas import Source


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    temp.replace(path)


def run(
    sources: list[Source], output: Path, offline_root: Path | None = None,
    *, backend: str = 'http', headless: bool = False,
) -> tuple[dict, Path]:
    if backend not in ('http', 'selenium'):
        raise ValueError('backend must be http or selenium')
    output.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8]
    run_dir = output/'reports'/run_id
    run_dir.mkdir(parents=True)
    records, candidate_chunks = [], []
    # Permission also applies to redirect destinations, not just initial URLs.
    allowed = {
        s.url for s in sources
        if s.fetch_method == 'html'
        and s.permission_review == 'approved'
        and s.status not in ('blocked', 'retired')
    }
    with httpx.Client(timeout=20, follow_redirects=False, headers={'User-Agent': 'AirlinePolicyResearch/0.1'}) as client:
        for source in sources:
            now = datetime.now(timezone.utc).isoformat()
            record = dict(source_id=source.source_id, airline=source.airline, topics=source.topics,
                          jurisdiction=source.jurisdiction, requested_url=source.url, final_url=None,
                          last_checked_at=now, fetched_at=None, http_status=None, content_type=None,
                          checksum=None, raw_path=None, permission_review=source.permission_review,
                          status='review', failure_reason=None, mode='offline' if offline_root else backend,
                          snapshot_kind='rendered_dom' if not offline_root and backend == 'selenium' else 'html')
            try:
                if source.fetch_method == 'link_only':
                    record['status'] = 'link_only'
                    continue
                if source.status in ('blocked', 'retired') or source.permission_review == 'rejected':
                    record['status'] = source.status if source.status in ('blocked', 'retired') else 'blocked'
                    continue
                if offline_root:
                    # Legacy files can only resolve an unambiguous category URL.
                    paths = []
                    for category in source.inventory_categories:
                        matching = [s for s in sources if s.inventory_key == source.inventory_key and category in s.inventory_categories]
                        p = offline_root/source.inventory_key/(category+'.html')
                        if len(matching) == 1 and p.is_file():
                            paths.append(p)
                    exact = offline_root/source.source_id
                    if exact.is_file():
                        paths = [exact]
                    if not paths:
                        record['status'] = 'missing'
                        continue
                    raw = paths[0].read_bytes()
                    record['offline_input'] = str(paths[0])
                    # Original fetch time and HTTP headers are unknown for legacy files.
                else:
                    if source.permission_review != 'approved':
                        record['status'] = 'permission_pending'
                        continue
                    if backend == 'selenium':
                        page = fetch_browser(source.url, allowed, headless=headless)
                        raw = page.content
                        record.update(final_url=page.final_url, fetched_at=now)
                    else:
                        response = fetch(source.url, allowed, client)
                        raw = response.content
                        record.update(final_url=str(response.url), fetched_at=now, http_status=response.status_code,
                                      content_type=response.headers.get('content-type'), etag=response.headers.get('etag'),
                                      last_modified=response.headers.get('last-modified'))
                digest = hashlib.sha256(raw).hexdigest()
                record['checksum'] = 'sha256:'+digest
                raw_path = output/'raw'/source.source_id/(digest+'.html')
                raw_path.parent.mkdir(parents=True, exist_ok=True)
                existed = raw_path.exists()
                if existed and hashlib.sha256(raw_path.read_bytes()).hexdigest() != digest:
                    raise ValueError('Existing snapshot failed checksum verification')
                if not existed:
                    raw_path.write_bytes(raw)
                record['raw_path'] = str(raw_path)
                document = parse_html(raw, source)
                base = output/'extracted'/source.source_id/digest
                write_json(base.with_suffix('.json'), document.model_dump())
                base.with_suffix('.md').write_text('\n\n'.join(b.text for b in document.blocks)+'\n', encoding='utf-8')
                candidate_chunks.extend(c.model_dump() for c in chunks(document, source, record['fetched_at']))
                record.update(status='needs_review', unchanged_snapshot=existed, quality_flags=document.quality_flags,
                              extraction_validation='passed_structural_checks', content_review='pending')
            except (ValueError, OSError, httpx.HTTPError) as exc:
                record['status'] = 'blocked' if isinstance(exc, BlockedPage) else 'failed'
                if isinstance(exc, httpx.HTTPStatusError):
                    record['http_status'] = exc.response.status_code
                    if exc.response.status_code in (401, 403, 429):
                        record['status'] = 'blocked'
                record['failure_reason'] = str(exc)
            finally:
                records.append(record)
    # Run-scoped output prevents a partial rerun from leaving stale approved chunks.
    (run_dir/'candidates.jsonl').write_text(''.join(json.dumps(c, ensure_ascii=False)+'\n' for c in candidate_chunks), encoding='utf-8')
    (run_dir/'approved.jsonl').write_text('', encoding='utf-8')
    coverage = Counter((r['airline'], t, r['jurisdiction'], r['status']) for r in records for t in r['topics'])
    report = dict(schema_version=1, run_id=run_id, sources=records, counts=dict(Counter(r['status'] for r in records)),
                  candidate_chunks=len(candidate_chunks), approved_chunks=0,
                  coverage=[dict(airline=a, topic=t, jurisdiction=j, status=s, count=n) for (a,t,j,s),n in coverage.items()],
                  limitations=['HTML only; PDF/OCR is not implemented. Selenium snapshots are rendered DOM, not original HTTP bodies.',
                               'Selenium HTTP status and response headers are unknown; final-URL checks happen after browser navigation.',
                               'Candidate chunks require permission, context and content review; none are approved automatically.',
                               'Offline input does not establish original fetch time, source freshness or permission.'])
    write_json(run_dir/'ingest.json', report)
    return report, run_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, default=Path('airline_sources.json'))
    parser.add_argument('--sources', type=Path, default=Path('configs/sources.yaml'))
    parser.add_argument('--init-registry', action='store_true')
    parser.add_argument('--airlines', nargs='+', choices=['american','delta'], default=['american','delta'])
    parser.add_argument('--categories', nargs='+')
    parser.add_argument('--offline-root', type=Path)
    parser.add_argument('--backend', choices=['http', 'selenium'], default='http')
    parser.add_argument('--headless', action='store_true', help='Run Selenium Chrome without a visible window')
    parser.add_argument('--output', type=Path, default=Path('data'))
    args = parser.parse_args(argv)
    if args.init_registry:
        if args.sources.exists():
            parser.error('Registry already exists; preserve review decisions and update explicitly')
        args.sources.parent.mkdir(parents=True, exist_ok=True)
        args.sources.write_text(yaml.safe_dump([s.model_dump() for s in candidates(args.inventory)], sort_keys=False), encoding='utf-8')
        return 0
    sources = load_registry(args.sources, args.inventory)
    if args.categories:
        unknown = set(args.categories) - {c for s in sources for c in s.inventory_categories}
        if unknown:
            parser.error(f'Unknown categories: {sorted(unknown)}')
    sources = [s for s in sources if s.airline in args.airlines and
               (not args.categories or set(s.inventory_categories) & set(args.categories))]
    if not sources:
        parser.error('Selection contains no sources')
    report, path = run(sources, args.output, args.offline_root, backend=args.backend, headless=args.headless)
    print(json.dumps({'report': str(path/'ingest.json'), 'counts': report['counts'],
                      'candidate_chunks': report['candidate_chunks'], 'approved_chunks': 0}))
    return 1 if any(r['status'] in ('failed','blocked','missing','permission_pending') for r in report['sources']) else 0


if __name__ == '__main__':
    raise SystemExit(main())
