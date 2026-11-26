#!/usr/bin/env python3
from __future__ import annotations

import email.utils
import hashlib
import html
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

SOURCE_URL = "https://www.alemannia-aachen.de/aktuelles/nachrichten/"
OUTPUT = Path("public/rss.xml")
MAX_ITEMS = 50
TZ = ZoneInfo("Europe/Berlin")
MONTHS = {
    "januar": 1, "februar": 2, "maerz": 3, "märz": 3, "april": 4,
    "mai": 5, "juni": 6, "juli": 7, "august": 8, "september": 9,
    "oktober": 10, "november": 11, "dezember": 12,
}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def parse_date(text: str) -> datetime | None:
    match = re.search(
        r"(?:Mo|Di|Mi|Do|Fr|Sa|So),?\s*(\d{1,2})\.\s*([A-Za-zÄÖÜäöüß]+)\s+(\d{4})",
        text,
        re.IGNORECASE,
    )
    if not match:
        return None
    day, month_name, year = match.groups()
    month = MONTHS.get(month_name.casefold())
    return datetime(int(year), month, int(day), 12, 0, tzinfo=TZ) if month else None


def candidate_blocks(soup: BeautifulSoup):
    # The site currently exposes each item as a list/article-like block. The
    # fallbacks make the scraper less brittle if the surrounding markup changes.
    selectors = ["main li", "main article", ".news-list li", ".news-list article", "li"]
    seen = set()
    for selector in selectors:
        for block in soup.select(selector):
            marker = id(block)
            if marker not in seen:
                seen.add(marker)
                yield block


def scrape() -> list[dict]:
    response = requests.get(
        SOURCE_URL,
        timeout=30,
        headers={"User-Agent": "AlemanniaRSS/1.0 (+GitHub Actions; personal feed generator)"},
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    items, used_urls = [], set()

    for block in candidate_blocks(soup):
        block_text = clean(block.get_text(" ", strip=True))
        published = parse_date(block_text)
        if not published:
            continue

        links = [a for a in block.find_all("a", href=True) if clean(a.get_text(" ", strip=True))]
        if not links:
            continue

        # Prefer the article/title link and ignore category navigation links.
        link = max(links, key=lambda a: len(clean(a.get_text(" ", strip=True))))
        title = clean(link.get_text(" ", strip=True))
        url = urljoin(SOURCE_URL, link["href"])
        if url in used_urls or title.lower() in {"weiterlesen", "mehr"}:
            continue

        description = block_text
        description = re.sub(r"^(?:Mo|Di|Mi|Do|Fr|Sa|So),?\s*\d{1,2}\.\s*[A-Za-zÄÖÜäöüß]+\s+\d{4}\s*", "", description, flags=re.I)
        if description.startswith(title):
            description = description[len(title):].strip()
        description = re.sub(r"\s*(weiterlesen|mehr)\s*$", "", description, flags=re.I).strip()

        used_urls.add(url)
        items.append({"title": title, "url": url, "description": description, "published": published})

    if not items:
        raise RuntimeError("Keine Nachrichten gefunden. Vermutlich hat sich das HTML der Quellseite geändert.")

    items.sort(key=lambda i: i["published"], reverse=True)

    items.insert(0, {
        "title": "TEST: Quellenkennzeichnung",
        "url": SOURCE_URL + "#rss-quellentest",
        "description": "Dies ist ein Testeintrag zur Darstellung der Quellenkennzeichnung in Tickaroo.",
        "published": datetime.now(TZ),
    })

    return items[:MAX_ITEMS]


def cdata(value: str) -> str:
    return "<![CDATA[" + value.replace("]]>", "]]]]><![CDATA[>") + "]] >".replace(" ", "")


def build_feed(items: list[dict]) -> str:
    now = datetime.now(TZ)
    channel = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
        '<channel>',
        '<title>Alemannia Aachen – Nachrichten</title>',
        f'<link>{html.escape(SOURCE_URL)}</link>',
        '<description>Inoffizieller RSS-Feed der Nachrichtenübersicht von Alemannia Aachen</description>',
        '<language>de-de</language>',
        f'<lastBuildDate>{email.utils.format_datetime(now)}</lastBuildDate>',
        '<generator>aleman­nia-rss GitHub Action</generator>',
        '<atom:link href="rss.xml" rel="self" type="application/rss+xml" />',
    ]
    for item in items:
        guid = hashlib.sha256(item["url"].encode()).hexdigest()
        channel.extend([
            '<item>',
            f'<title>{html.escape(item["title"])}</title>',
            f'<link>{html.escape(item["url"])}</link>',
            f'<guid isPermaLink="false">{guid}</guid>',
            f'<pubDate>{email.utils.format_datetime(item["published"])}</pubDate>',
            f'<description>{cdata("<strong>Quelle: Alemannia Aachen</strong><br><br>" + item["description"])}</description>',
        ])
    channel.extend(['</channel>', '</rss>', ''])
    return "\n".join(channel)


def main():
    items = scrape()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_feed(items), encoding="utf-8")
    (OUTPUT.parent / ".nojekyll").touch()
    print(f"RSS-Feed mit {len(items)} Einträgen geschrieben: {OUTPUT}")


if __name__ == "__main__":
    main()
