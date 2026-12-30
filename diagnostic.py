#!/usr/bin/env python3
"""Read-only diagnostic for CB01 RSS endpoints. Does not access Feedly accounts."""

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import xml.etree.ElementTree as ET

TARGETS = [
    ("cb01 feed / browser-like", "https://cb01.uno/feed/",
     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"),
    ("cb01 feed / Feedly UA", "https://cb01.uno/feed/", "Feedly/1.0"),
    ("strada101 home / browser-like", "https://strada101.club/",
     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"),
    ("strada101 feed / browser-like", "https://strada101.club/feed/",
     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"),
]

def local_name(tag):
    return tag.rsplit("}", 1)[-1].lower()

def extract_items(data):
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return None

    found = []
    for node in root.iter():
        if local_name(node.tag) in ("item", "entry"):
            values = {}
            for child in list(node):
                key = local_name(child.tag)
                if key in ("title", "link", "pubdate", "published", "updated", "date", "guid", "id"):
                    value = child.attrib.get("href", "") if key == "link" else "".join(child.itertext()).strip()
                    if value and key not in values:
                        values[key] = value
            found.append(values)
    return found

def show(label, url, user_agent):
    print("\\n" + "=" * 78)
    print(f"TEST: {label}")
    print(f"URL: {url}")
    req = Request(url, headers={
        "User-Agent": user_agent,
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.9, */*;q=0.8",
    })
    try:
        with urlopen(req, timeout=25) as response:
            data = response.read(2_000_000)
            print(f"HTTP: {response.status}")
            print(f"FINAL URL: {response.geturl()}")
            print(f"CONTENT-TYPE: {response.headers.get('Content-Type', '(missing)')}")
            print(f"BYTES READ: {len(data)}")
            items = extract_items(data)
            if items is None:
                print("XML: no (response is not well-formed XML)")
                preview = data[:350].decode("utf-8", errors="replace").replace("\\n", " ")
                print(f"BODY PREVIEW: {preview}")
            else:
                print(f"XML: yes; entries/items: {len(items)}")
                for i, item in enumerate(items[:10], 1):
                    title = item.get("title", "(no title)")
                    date = (item.get("pubdate") or item.get("published") or
                            item.get("updated") or item.get("date") or "(no date)")
                    link = item.get("link") or item.get("guid") or item.get("id") or "(no link)"
                    print(f"{i:02d}. {title[:180]}")
                    print(f"    DATE: {date}")
                    print(f"    LINK: {link[:250]}")
    except HTTPError as exc:
        print(f"HTTP ERROR: {exc.code} {exc.reason}")
        print(f"FINAL URL: {exc.geturl()}")
        print(f"BODY PREVIEW: {exc.read(350).decode('utf-8', errors='replace')}")
    except (URLError, TimeoutError, OSError) as exc:
        print(f"REQUEST ERROR: {type(exc).__name__}: {exc}")

if __name__ == "__main__":
    print("CB01 RSS bridge diagnostic — read-only; no account credentials used")
    print("UTC run time:", datetime.now(timezone.utc).isoformat())
    for test in TARGETS:
        show(*test)
