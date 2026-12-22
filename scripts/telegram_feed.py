"""Update the README with the latest posts from a public Telegram channel.

Reads the public web preview (t.me/s/<channel>), skips order receipts,
strips emoji, and writes the newest posts between the TELEGRAM-FEED markers.
Standard library only.
"""
from __future__ import annotations

import html
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

CHANNEL = "developertpt"
LIMIT = 5
MAX_LEN = 140
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- TELEGRAM-FEED:START -->", "<!-- TELEGRAM-FEED:END -->"
SKIP_MARKERS = ("رسید تراکنش", "سفارش: #")

EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF"
    "\U0000FE0F\U0000200D\U000020E3\U00002190-\U000021FF\U00002500-\U0000257F]"
)


def fetch(channel: str) -> str:
    req = urllib.request.Request(
        f"https://t.me/s/{channel}", headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", fragment)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = EMOJI.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace("|", "/").replace("[", "(").replace("]", ")")
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN].rsplit(" ", 1)[0] + "…"
    return text


def parse(page: str) -> list[dict]:
    posts = []
    blocks = re.split(r'(?=<div class="tgme_widget_message_wrap)', page)
    for block in blocks:
        pid = re.search(r'data-post="([^"]+)"', block)
        body = re.search(
            r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, re.S
        )
        when = re.search(r'<time datetime="([^"]+)"', block)
        if not (pid and body):
            continue
        raw = html.unescape(re.sub(r"<[^>]+>", " ", body.group(1)))
        if any(marker in raw for marker in SKIP_MARKERS):
            continue
        text = clean(body.group(1))
        if not text:
            continue
        date = ""
        if when:
            date = datetime.fromisoformat(when.group(1)).strftime("%Y-%m-%d")
        posts.append({"id": pid.group(1), "text": text, "date": date})
    unique, seen = [], set()
    for post in reversed(posts):
        if post["text"] in seen:
            continue
        seen.add(post["text"])
        unique.append(post)
    return unique[:LIMIT]


def render(posts: list[dict]) -> str:
    rows = ["| Date | Post |", "| :-- | --: |"]
    for p in posts:
        rows.append(
            f"| `{p['date']}` | <a href=\"https://t.me/{p['id']}\">{p['text']}</a> |"
        )
    return "\n".join(rows)


def main() -> int:
    posts = parse(fetch(CHANNEL))
    if not posts:
        print("No posts parsed; leaving README unchanged.")
        return 0
    readme = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(readme):
        print("Markers not found in README.", file=sys.stderr)
        return 1
    updated = pattern.sub(f"{START}\n{render(posts)}\n{END}", readme)
    if updated != readme:
        README.write_text(updated, encoding="utf-8")
        print(f"README updated with {len(posts)} posts.")
    else:
        print("No changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
