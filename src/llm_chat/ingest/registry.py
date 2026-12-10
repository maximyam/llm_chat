"""Derive curated source candidates without modifying the multi-airline inventory."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import yaml
from llm_chat.schemas import Source

AIRLINES = {"AmericanAirlines": ("american", "www.aa.com"), "DeltaAirLines": ("delta", "www.delta.com")}
TOPICS = {"CHECKED_BAGGAGE": "standard_baggage", "CARRY_ON": "standard_baggage",
          "OVERSIZED": "special_baggage", "SPECIAL_ITEM": "special_baggage",
          "PETS": "pets", "RESTRICTED_ITEM": "restricted_items",
          "TRAVEL_INFORMATION": "travel_information", "TERMS_AND_CONDITIONS": "fare_rules"}


def candidates(inventory: Path) -> list[Source]:
    data = json.loads(inventory.read_text(encoding="utf-8"))
    result = []
    for key, (airline, host) in AIRLINES.items():
        entry = data["airlines"][key]
        grouped = {}
        for category, urls in entry["AIRLINE_DATA"].items():
            if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
                raise ValueError(f"{key}/{category}: expected URL list")
            for url in urls:
                parsed = urlsplit(url)
                if parsed.scheme != "https" or parsed.username or parsed.password or not parsed.hostname:
                    raise ValueError(f"Invalid inventory URL for {key}")
                grouped.setdefault(url, []).append(category)
        for url, categories in grouped.items():
            topic = [TOPICS[c] for c in categories if c in TOPICS]
            if "DELAYED" in categories:
                topic.append("baggage_disruption" if "/baggage/" in url or "nettracer" in url else "flight_disruption")
            if "/cancel-flight" in url:
                topic.append("refunds")
            link_only = urlsplit(url).hostname != host or "explore-top-destinations" in url or "track-checked-baggage" in url
            digest = hashlib.sha256(url.encode()).hexdigest()[:16]
            result.append(Source(source_id=f"{airline}-{digest}", title=urlsplit(url).path.rstrip('/').split('/')[-1],
                                 url=url, publisher=entry["AIRLINE_NAME"], airline=airline,
                                 topics=sorted(set(topic)), inventory_categories=categories, inventory_key=key,
                                 fetch_method="link_only" if link_only else "html",
                                 notes="Candidate only; permission, extraction and context review required."))
    return result


def load_registry(path: Path, inventory: Path) -> list[Source]:
    sources = [Source.model_validate(s) for s in yaml.safe_load(path.read_text(encoding="utf-8"))]
    allowed = {s.source_id: s for s in candidates(inventory)}
    if len({s.source_id for s in sources}) != len(sources):
        raise ValueError("Duplicate source IDs")
    for s in sources:
        base = allowed.get(s.source_id)
        if base is None or any(getattr(s, k) != getattr(base, k) for k in
                               ("url", "airline", "inventory_key", "inventory_categories", "fetch_method")):
            raise ValueError(f"Registry identity differs from inventory: {s.source_id}")
    return sources
