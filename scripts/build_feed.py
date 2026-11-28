#!/usr/bin/env python3
"""note の RSS から最新記事を取り出し、latest.json を書き出す。

標準ライブラリだけで動く（Python 3.8 以降）。
失敗したとき（取得・解析の失敗、有効な記事が足りないとき）は
終了コード 1 で止まり、出力ファイルには手を付けない。
"""

import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED_URL = "https://note.com/tank_ai/rss"
ARTICLE_URL = re.compile(r"^https://note\.com/tank_ai/n/[A-Za-z0-9]+$")
LIMIT = 4
USER_AGENT = "tanu-note-feed (+https://github.com/tanuu5/tanu-note-feed)"


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def fetch(url, retries=3, timeout=30):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError("HTTP %d" % response.status)
                return response.read()
        except Exception as error:  # noqa: BLE001 - 取得の失敗はすべてやり直す
            last_error = error
            print("fetch attempt %d failed: %s" % (attempt, error), file=sys.stderr)
            if attempt < retries:
                time.sleep(5 * attempt)
    fail("RSS を取得できませんでした: %s" % last_error)


def text_of(item, tag):
    element = item.find(tag)
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def parse_items(xml_bytes):
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as error:
        fail("XML を解析できませんでした: %s" % error)
    channel = root.find("channel")
    if root.tag != "rss" or channel is None:
        fail("RSS 2.0 の形ではありません")
    return channel.findall("item")


def to_entry(item):
    """1 件分を辞書にする。必須項目が欠けている・記事でないときは None。"""
    title = re.sub(r"\s+", " ", text_of(item, "title")).strip()
    url = text_of(item, "link")
    pub_date = text_of(item, "pubDate")
    if not title or not ARTICLE_URL.match(url) or not pub_date:
        return None
    try:
        published = parsedate_to_datetime(pub_date)
    except (TypeError, ValueError):
        return None
    if published is None or published.tzinfo is None:
        return None
    return {"title": title, "publishedAt": published.isoformat(), "url": url, "_sort": published}


def select(items):
    entries = [entry for entry in (to_entry(item) for item in items) if entry]
    entries.sort(key=lambda entry: entry["_sort"], reverse=True)
    seen = set()
    result = []
    for entry in entries:
        if entry["url"] in seen:
            continue
        seen.add(entry["url"])
        result.append({key: entry[key] for key in ("title", "publishedAt", "url")})
        if len(result) == LIMIT:
            break
    return result


def write_json(path, data):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    handle, temp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    os.replace(temp_path, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="public/latest.json", help="書き出し先")
    parser.add_argument("--input", help="RSS を URL から取らず、このファイルから読む（試験用）")
    args = parser.parse_args()

    if args.input:
        with open(args.input, "rb") as stream:
            xml_bytes = stream.read()
    else:
        xml_bytes = fetch(FEED_URL)

    items = parse_items(xml_bytes)
    selected = select(items)

    if not selected:
        fail("有効な記事が 0 件でした（item %d 件）" % len(items))
    if len(items) >= LIMIT and len(selected) < LIMIT:
        fail("item が %d 件あるのに、有効な記事が %d 件しかありません" % (len(items), len(selected)))

    write_json(args.out, selected)
    print("wrote %d articles to %s (items in feed: %d)" % (len(selected), args.out, len(items)))
    for entry in selected:
        print("  %s  %s  %s" % (entry["publishedAt"], entry["url"], entry["title"]))


if __name__ == "__main__":
    main()
