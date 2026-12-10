from pathlib import Path
import json
import httpx
import pytest
from llm_chat.ingest.registry import candidates, load_registry
from llm_chat.ingest.parse_html import parse_html
from llm_chat.ingest.chunk import chunks
from llm_chat.ingest.pipeline import run
from llm_chat.ingest.fetch import fetch
from llm_chat.schemas import Chunk, Document

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def sources():
    return candidates(ROOT/'airline_sources.json')


@pytest.fixture
def html():
    # Original synthetic fixture: no airline policy claims or redistributed content.
    return b'''<html><title>Parser fixture</title><body><nav>OUTSIDE NAV</nav><main id="main-content">
    <nav>INNER NAV</nav><h1 id="carry">Sample baggage</h1>
    <p>General sample rule with conditions and units; this is synthetic content for parser tests only.</p>
    <h2 id="limits">Size restrictions</h2><table><caption>Example limits</caption>
    <tr><th>Item</th><th colspan="2">Dimensions</th></tr>
    <tr><th scope="row">Sample bag</th><td>20 cm</td><td>30 cm</td></tr></table>
    <p id="note">Except when the sample exception applies. <a href="#limits">See limits</a></p>
    <h2>Another section</h2><ul><li>First item</li><li>Second item</li></ul>
    </main></body></html>'''


def test_inventory_and_registry(sources):
    assert len(sources) == 58
    assert {s.airline for s in sources} == {'american','delta'}
    assert len({s.source_id for s in sources}) == len(sources)
    overview = next(s for s in sources if s.url == 'https://www.delta.com/us/en/baggage/overview')
    assert set(overview.inventory_categories) == {'CHECKED_BAGGAGE','CARRY_ON'}
    assert len(load_registry(ROOT/'configs/sources.yaml', ROOT/'airline_sources.json')) == 58
    assert next(s for s in sources if 'explore-top-destinations' in s.url).fetch_method == 'link_only'
    assert next(s for s in sources if '/baggage/delayed-' in s.url).topics == ['baggage_disruption']


@pytest.mark.parametrize('airline', ['american','delta'])
def test_order_tables_locations_and_chunk_contract(sources, html, airline):
    source = next(s for s in sources if s.airline == airline)
    doc = parse_html(html, source)
    Document.model_validate_json(doc.model_dump_json())
    assert [b.kind for b in doc.blocks] == ['heading','paragraph','heading','table','paragraph','heading','list_item','list_item']
    assert 'NAV' not in ' '.join(b.text for b in doc.blocks)
    table = doc.blocks[3]
    assert table.rows[0][1].colspan == 2
    assert table.caption == 'Example limits'
    assert 'Except' in doc.blocks[4].text
    assert doc.blocks[4].links[0]['url'] == source.url+'#limits'
    result = chunks(doc, source, None)
    assert result == chunks(doc, source, None)
    for c in result:
        Chunk.model_validate_json(c.model_dump_json())
        assert c.page_numbers == [] and c.fetched_at is None and c.reviewed_at is None
        assert c.verification_status == 'needs_review'
        assert set(c.required_context_ids) == {other.chunk_id for other in result if other != c}
    from bs4 import BeautifulSoup
    raw = BeautifulSoup(html, 'html.parser')
    for block in doc.blocks:
        assert raw.select_one(block.location.dom_path) is not None


def test_blocked_or_unknown_layout(sources):
    with pytest.raises(ValueError, match='challenge'):
        parse_html(b'<title>Access Denied</title><main>blocked</main>', sources[0])
    with pytest.raises(ValueError, match='selector'):
        parse_html(b'<body><p>Not a recognised layout</p></body>', sources[0])


def test_repeat_offline_and_no_stale_fallback(sources, tmp_path):
    source = next(s for s in sources if s.airline == 'american' and 'CARRY_ON' in s.inventory_categories)
    first, first_path = run([source], tmp_path/'out', ROOT/'data_raw')
    second, _ = run([source], tmp_path/'out', ROOT/'data_raw')
    assert first['candidate_chunks'] > 0
    assert second['sources'][0]['unchanged_snapshot']
    assert list((tmp_path/'out'/'raw'/source.source_id).glob('*.html')).__len__() == 1
    assert (first_path/'approved.jsonl').read_text() == ''
    assert first['sources'][0]['fetched_at'] is None
    assert all(json.loads(line)['airline'] == 'american' for line in (first_path/'candidates.jsonl').read_text().splitlines())
    missing, _ = run([source], tmp_path/'out', tmp_path/'missing')
    assert missing['sources'][0]['status'] == 'missing'
    assert missing['candidate_chunks'] == 0


def test_network_permission_gate(sources, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Network should not run before permission review')
    monkeypatch.setattr('llm_chat.ingest.pipeline.fetch', forbidden)
    report, _ = run([sources[0]], tmp_path)
    assert report['counts'] == {'permission_pending': 1}


def test_redirect_allowlist_and_http_errors():
    seen = []
    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(302, headers={'location': 'https://other.example/policy'})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ValueError, match='allowlist'):
            fetch('https://example.com/policy', {'https://example.com/policy'}, client, interval=0)
    assert seen == ['https://example.com/policy']
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403))) as client:
        with pytest.raises(httpx.HTTPStatusError):
            fetch('https://example.com/policy', {'https://example.com/policy'}, client, interval=0)


def test_failed_response_cannot_reuse_old_snapshot(sources, tmp_path, monkeypatch):
    source = next(s for s in sources if s.airline == 'american' and 'CARRY_ON' in s.inventory_categories)
    run([source], tmp_path, ROOT/'data_raw')
    source = source.model_copy(update={'permission_review': 'approved'})
    def denied(*args, **kwargs):
        request = httpx.Request('GET', source.url)
        response = httpx.Response(403, request=request)
        response.raise_for_status()
    monkeypatch.setattr('llm_chat.ingest.pipeline.fetch', denied)
    report, path = run([source], tmp_path)
    assert report['counts'] == {'blocked': 1}
    assert report['sources'][0]['http_status'] == 403
    assert not (path/'candidates.jsonl').read_text()
