"""Conservative ordered extraction with raw-DOM citation locations."""
import hashlib
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup, Tag
from llm_chat.schemas import Block, Cell, Document, Location, Source

SELECTORS = {"american": ["main#main-content", "#main-content", "main", '[role="main"]'],
             "delta": ["main", '[role="main"]', "#maincontent", "#main-content"]}


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def parse_html(raw: bytes, source: Source) -> Document:
    soup = BeautifulSoup(raw, "html.parser")
    title = clean(soup.title.get_text(' ', strip=True)) if soup.title else source.title
    if re.search(r"access denied|verify you are human|just a moment|captcha", title, re.I):
        raise ValueError("Access challenge instead of policy content")
    root, selector = None, None
    for candidate in SELECTORS[source.airline]:
        root = soup.select_one(candidate)
        if root is not None:
            selector = candidate
            break
    if root is None:
        raise ValueError("No supported main-content selector; layout review required")
    # Record locations before deleting boilerplate, so paths resolve in the raw snapshot.
    locations = {}
    for node in root.find_all(True):
        parts, current = [], node
        while isinstance(current, Tag) and current.name != '[document]':
            siblings = [x for x in current.parent.find_all(current.name, recursive=False)] if current.parent else [current]
            index = next(i for i, sibling in enumerate(siblings, 1) if sibling is current)
            parts.append(f"{current.name}:nth-of-type({index})")
            current = current.parent
        anchor_node = node if node.get('id') else node.find_parent(id=True)
        locations[id(node)] = Location(dom_path=' > '.join(reversed(parts)), anchor=anchor_node.get('id') if anchor_node else None)
    for node in root.select('script, style, noscript, nav, header, footer, [role="navigation"], [role="banner"], [role="contentinfo"]'):
        node.decompose()
    if len(clean(root.get_text(' ', strip=True))) < 100:
        raise ValueError("Suspiciously short policy content")
    flags, blocks, headings = [], [], []
    section_id, parent_id = 'section-0', None
    for node in root.find_all(re.compile(r'^(h[1-6]|p|li|table)$')):
        if node.find_parent(['table', 'p', 'li']) is not None:
            continue
        text = clean(node.get_text(' ', strip=True))
        if not text:
            continue
        kind = 'paragraph'
        rows, caption = [], None
        if node.name.startswith('h'):
            level = int(node.name[1])
            while headings and headings[-1][0] >= level:
                headings.pop()
            parent_id = headings[-1][2] if headings else None
            section_id = f'section-{len(blocks)}'
            headings.append((level, text, section_id))
            kind = 'heading'
        elif node.name == 'table':
            kind = 'table'
            caption = clean(node.caption.get_text(' ', strip=True)) if node.caption else None
            for tr in node.find_all('tr'):
                if tr.find_parent('table') is not node:
                    continue
                cells = []
                for cell in tr.find_all(['th', 'td'], recursive=False):
                    try:
                        cells.append(Cell(text=clean(cell.get_text(' ', strip=True)), header=cell.name == 'th',
                                          rowspan=int(cell.get('rowspan', 1)), colspan=int(cell.get('colspan', 1))))
                    except ValueError as exc:
                        raise ValueError('Invalid table cell span') from exc
                if cells:
                    rows.append(cells)
            if not rows or not any(c.header for row in rows for c in row):
                flags.append('table_missing_headers')
            flags.append('table_requires_visual_review')
            # Row rendering repeats all headers; raw cell spans remain in structured rows.
            headers = ' | '.join(c.text for row in rows for c in row if c.header)
            text = '\n'.join(filter(None, [caption, *[f'Headers: {headers}\nRow: ' + ' | '.join(c.text for c in row) for row in rows]]))
        elif node.name == 'li':
            kind = 'list_item'
        blocks.append(Block(block_id=f'block-{len(blocks)}', kind=kind, text=text,
                            heading_path=[h[1] for h in headings], section_id=section_id,
                            parent_section_id=parent_id, location=locations[id(node)], rows=rows, caption=caption,
                            links=[{'text': clean(a.get_text(' ', strip=True)), 'url': urljoin(source.url, a['href'])}
                                   for a in node.find_all('a', href=True)]))
    if not blocks:
        raise ValueError('No recognised policy blocks')
    flags.append('context_links_require_review')
    return Document(source_id=source.source_id, source_version='sha256:'+hashlib.sha256(raw).hexdigest(),
                    source_url=source.url, title=title, airline=source.airline, selector=selector,
                    blocks=blocks, quality_flags=sorted(set(flags)))
