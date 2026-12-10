"""Candidate chunks preserve coherent sections; oversize sections require review."""
from collections import defaultdict
from llm_chat.schemas import Chunk, Document, Source


def chunks(document: Document, source: Source, fetched_at: str | None) -> list[Chunk]:
    sections = defaultdict(list)
    for block in document.blocks:
        sections[block.section_id].append(block)
    prefix = f'{source.source_id}:{document.source_version[7:]}:'
    result = []
    for section, blocks in sections.items():
        text = '\n\n'.join(b.text for b in blocks)
        flags = list(document.quality_flags)
        # No arbitrary truncation of a rule or table. Token sizing is provisional.
        if len(text) > 2400:
            flags.append('oversize_section_requires_review')
        result.append(Chunk(chunk_id=prefix+section+':0', source_id=source.source_id,
                            source_version=document.source_version, title=document.title,
                            source_url=source.url, publisher=source.publisher, airline=source.airline,
                            topics=source.topics, jurisdiction=source.jurisdiction,
                            heading_path=blocks[0].heading_path, anchor=blocks[0].location.anchor,
                            fetched_at=fetched_at, section_id=section, parent_section_id=blocks[0].parent_section_id,
                            required_context_ids=[], locations=[b.location for b in blocks],
                            quality_flags=flags, text=text))
    # Conservative context closure: until human review narrows relationships, retain
    # the entire page as required context. Cross-page requirements remain unreviewed.
    for chunk in result:
        chunk.required_context_ids = [c.chunk_id for c in result if c.chunk_id != chunk.chunk_id]
    return result
