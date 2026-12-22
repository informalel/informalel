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
ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
SVG = ROOT / "assets" / "telegram-feed.svg"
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


def wrap(text: str, width: int = 70, max_lines: int = 2) -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        if len(line) + len(word) + 1 > width and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip("…") + "…"
    return lines


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_svg(posts: list[dict]) -> str:
    width, pad, top = 864, 24, 92
    font = "Vazirmatn,Tahoma,'Segoe UI',Ubuntu,Arial,sans-serif"
    parts, y = [], top
    for i, p in enumerate(posts):
        lines = wrap(p["text"])
        h = 44 + 22 * len(lines)
        delay = 0.15 * i
        bubble = [
            f'<g class="b" style="animation-delay:{delay:.2f}s">',
            f'<rect x="{pad + 54}" y="{y}" width="{width - 2 * pad - 54}" height="{h}" rx="14" fill="#182235" stroke="#24304a"/>',
            f'<circle cx="{pad + 22}" cy="{y + h - 18}" r="16" fill="url(#g)"/>',
            f'<path transform="translate({pad + 13} {y + h - 27}) scale(.75)" fill="#fff" d="M2 11.5 21 4l-3.2 16.2-5.6-4.6-3 2.9.4-4.4 7.6-7.2-9.6 6z"/>',
        ]
        ty = y + 26
        for line in lines:
            bubble.append(
                f'<text x="{width - pad - 18}" y="{ty}" class="m" text-anchor="end">{esc(line)}</text>'
            )
            ty += 22
        bubble.append(
            f'<text x="{pad + 72}" y="{y + h - 12}" class="d">{p["date"]}</text></g>'
        )
        parts.append("".join(bubble))
        y += h + 12
    height = y + 10
    head = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2aabee"/><stop offset="1" stop-color="#7c5cff"/></linearGradient><radialGradient id="glow" cx="1" cy="0" r="1"><stop offset="0" stop-color="#2aabee" stop-opacity=".16"/><stop offset="1" stop-color="#2aabee" stop-opacity="0"/></radialGradient></defs>
<style>.h{{font:800 19px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#e6eaf2}}.s{{font:500 13px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#8d99b2}}.m{{font:500 14.5px {font};fill:#e6eaf2}}.d{{font:600 11.5px 'Segoe UI',Ubuntu,monospace;fill:#2aabee}}.b{{opacity:0;animation:f .6s ease forwards}}@keyframes f{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}.live{{animation:p 1.6s ease-in-out infinite}}@keyframes p{{50%{{opacity:.25}}}}</style>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="18" fill="#0f1521" stroke="#222b3f"/>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="18" fill="url(#glow)"/>
<circle cx="{pad + 22}" cy="44" r="22" fill="url(#g)"/>
<path transform="translate({pad + 9} 31) scale(1.1)" fill="#fff" d="M2 11.5 21 4l-3.2 16.2-5.6-4.6-3 2.9.4-4.4 7.6-7.2-9.6 6z"/>
<text x="{pad + 58}" y="40" class="h">@{CHANNEL}</text>
<text x="{pad + 58}" y="60" class="s">Latest posts from my Telegram channel</text>
<circle cx="{width - pad - 52}" cy="44" r="5" fill="#3ddc84" class="live"/>
<text x="{width - pad - 40}" y="49" class="s">Live</text>
"""
    return head + "\n".join(parts) + "\n</svg>\n"


def render(posts: list[dict]) -> str:
    SVG.write_text(render_svg(posts), encoding="utf-8")
    links = " &middot; ".join(
        f'<a href="https://t.me/{p["id"]}">{p["date"]}</a>' for p in posts
    )
    return (
        f'<a href="https://t.me/{CHANNEL}"><img alt="Latest posts from @{CHANNEL}" src="assets/telegram-feed.svg" width="100%" /></a>\n'
        f'<p align="center"><sub>Open a post: {links}</sub></p>'
    )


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
