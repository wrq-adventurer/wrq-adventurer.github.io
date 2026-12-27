#!/usr/bin/env python3
"""Add a 'Muse 动态' section from collected Meta Muse updates.

Items are collected each morning by the assistant's 06:50 job into
radar/data/muse-items.json ([{title, summary, url, author, when}],
Chinese title/summary, original post verified via public search).
Section goes after 博主动态 (end of post), index group last. Window
48h, deduped against last 7 days, cap 3. No items -> no section.
Idempotent, never fails the workflow.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

DETAIL_HEADING = "## Muse 动态"
INDEX_HEADING = "**Muse 动态**"
NUMBERED_RE = re.compile(r"^\d+\. ")
URL_RE = re.compile(r"https?://[^\s)]+")
HOURS = 48
SEEN_DAYS = 7
PICK_COUNT = 3


def excerpt(text: str, limit: int = 280) -> str:
    flat = text.replace("\n", " ")
    return flat if len(flat) <= limit else flat[:limit].rstrip() + "…"


def load_seen(posts_dir, today):
    seen = set()
    for back in range(SEEN_DAYS):
        path = os.path.join(posts_dir, f"daily-{today - timedelta(days=back):%Y-%m-%d}.md")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                seen.update(URL_RE.findall(f.read()))
    return seen


def remove_existing(lines):
    out, i = [], 0
    while i < len(lines):
        if lines[i] == INDEX_HEADING:
            i += 1
            while i < len(lines) and NUMBERED_RE.match(lines[i]):
                i += 1
            if i < len(lines) and lines[i] == "":
                i += 1
            continue
        if lines[i] == DETAIL_HEADING:
            i += 1
            while i < len(lines) and not lines[i].startswith("## "):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return out


def run() -> int:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    posts_dir = os.path.join(os.path.dirname(script_dir), "content", "posts")
    today = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    post_path = os.path.join(posts_dir, f"daily-{today:%Y-%m-%d}.md")
    if not os.path.isfile(post_path):
        print(f"NO_POST {today} (skipping muse section)")
        return 0
    with open(post_path, encoding="utf-8") as f:
        post = f.read()

    items = []
    items_file = os.path.join(script_dir, "data", "muse-items.json")
    if os.path.isfile(items_file):
        try:
            with open(items_file, encoding="utf-8") as f:
                for row in json.load(f):
                    when = datetime.fromisoformat(row["when"].replace("Z", "+00:00"))
                    if when.tzinfo is None:
                        when = when.replace(tzinfo=timezone.utc)
                    items.append({"title": row["title"], "summary": row.get("summary", ""),
                                  "author": row.get("author", ""), "url": row["url"],
                                  "when": when})
        except Exception as exc:
            print(f"WARN muse-items.json unreadable: {exc}")
    print(f"LOADED {len(items)} collected Muse items")

    cutoff = datetime.now(timezone.utc) - timedelta(hours=HOURS)
    seen = load_seen(posts_dir, today)
    seen -= set(URL_RE.findall(post))
    fresh = [it for it in items if it["when"] >= cutoff and it["url"] not in seen]
    fresh.sort(key=lambda it: it["when"], reverse=True)
    picked, used = [], set()
    for it in fresh:
        if it["url"] in used:
            continue
        used.add(it["url"])
        picked.append(it)
        if len(picked) >= PICK_COUNT:
            break
    print(f"PICKED {len(picked)} Muse items")

    lines = remove_existing(post.split("\n"))
    if picked:
        group = [INDEX_HEADING]
        for i, it in enumerate(picked, 1):
            group.append(f"{i}. [{excerpt(it['title'], 42)}](#item-muse-{i})")
        anchor = None
        for j, line in enumerate(lines):
            if re.match(r"^\*\*.+\*\*$", line):
                anchor = j
        if anchor is not None:
            k = anchor + 1
            while k < len(lines) and NUMBERED_RE.match(lines[k]):
                k += 1
            block = [""] + group
            if k >= len(lines) or lines[k] != "":
                block.append("")
            lines = lines[:k] + block + lines[k:]
        detail = [DETAIL_HEADING, ""]
        for i, it in enumerate(picked, 1):
            stamp = it["when"].astimezone(ZoneInfo("Asia/Shanghai")).strftime("%m-%d %H:%M")
            detail.append(f'<a id="item-muse-{i}"></a>')
            detail.append(f"### [{it['title']}]({it['url']})")
            detail.append("")
            meta = " · ".join(x for x in (it["author"], stamp) if x)
            if meta:
                detail.append(meta)
                detail.append("")
            if it["summary"]:
                detail.append(excerpt(it["summary"], 500))
                detail.append("")
        while lines and lines[-1] in ("", "---"):
            lines.pop()
        lines = lines + ["", "---", ""] + detail
    if lines != post.split("\n"):
        with open(post_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"UPDATED {post_path}")
    return 0


def main() -> int:
    try:
        return run()
    except Exception as exc:  # never fail the workflow
        print(f"WARN muse_section failed, skipping: {exc}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
