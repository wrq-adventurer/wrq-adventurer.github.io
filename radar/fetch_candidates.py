#!/usr/bin/env python3
"""Fetch digest candidates WITHOUT any AI call, for Muse preselection.

Reuses Horizon's scrapers with data/config.github.json (same sources as
the 07:23 workflow), merges cross-source duplicates, caps round-robin
by sub-source (same cap as analysis), and writes candidates as JSON:
[{title, url, source, profile, published, summary}].

Run on the VM by the 06:50 collection job:
    cd radar && ~/.local/bin/uv run python fetch_candidates.py --out /tmp/candidates.json

Muse reads the candidates, picks/scores them against
radar/taste-charter.md, and writes radar/data/muse-selection.json;
the 07:23 workflow then uses that selection instead of Groq scoring
(see src/orchestrator.py analyze_items). Fetch-only: no AI client is
created, no Groq quota is spent. Single-source failures are skipped
by Horizon's fetch report, same as the workflow run.
"""
import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.orchestrator import HorizonOrchestrator, cap_items_for_analysis
from src.storage.manager import StorageManager


async def fetch(hours: int, cap: int) -> list[dict]:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)  # profiles_dir etc. are relative to radar/
    storage = StorageManager(
        data_dir=os.path.join(script_dir, "data"),
        config_path=os.path.join(script_dir, "data", "config.github.json"),
    )
    config = storage.load_config()
    orchestrator = HorizonOrchestrator(config, storage)
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    items = await orchestrator.fetch_all_sources(since)
    if orchestrator.last_fetch_report:
        for outcome in orchestrator.last_fetch_report.outcomes:
            print(f"SOURCE {outcome.source_name}: {outcome.status} "
                  f"({len(outcome.items)} items)"
                  + (f" error={outcome.error}" if outcome.error else ""),
                  file=sys.stderr)
    merged = orchestrator.merge_cross_source_duplicates(items)
    capped = cap_items_for_analysis(merged, limit=cap)
    candidates = []
    for item in capped:
        profile = item.profile if isinstance(item.profile, str) else None
        candidates.append({
            "title": item.title,
            "url": str(item.url),
            "source": f"{item.source_type.value}/"
                      f"{HorizonOrchestrator._sub_source_label(item)}",
            "profile": profile,
            "published": item.published_at.isoformat(),
            "summary": (item.content or "")[:600],
        })
    print(f"FETCHED {len(items)} merged {len(merged)} capped {len(capped)}",
          file=sys.stderr)
    return candidates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--cap", type=int, default=50)
    parser.add_argument("--out", default="/tmp/muse-candidates.json")
    args = parser.parse_args()
    # VM NO_PROXY may carry a bare IPv6 entry (::1) that httpx cannot
    # parse as a URL pattern and crashes client creation; drop those.
    for key in ("NO_PROXY", "no_proxy"):
        if os.environ.get(key):
            kept = [p for p in os.environ[key].split(",")
                    if "::" not in p]
            os.environ[key] = ",".join(kept)
    candidates = asyncio.run(fetch(args.hours, args.cap))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(candidates, f, ensure_ascii=False, indent=2)
    print(f"WROTE {len(candidates)} candidates to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
