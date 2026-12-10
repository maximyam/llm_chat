"""Run from repository root after `pip install -e .`."""
from llm_chat.ingest.pipeline import main

if __name__ == '__main__':
    raise SystemExit(main())
