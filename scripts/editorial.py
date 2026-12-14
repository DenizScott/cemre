"""Refresh reviewed Turkish promotions only while their source still confirms the terms."""

import argparse
import html
import json
import os
import re
import unicodedata
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

import requests
from lxml import etree, html as parser

DATA = Path(__file__).resolve().parents[1] / "data" / "editorial.json"
TR = timezone(timedelta(hours=3))
MAX_SIZE = 8 * 1024 * 1024


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("\u0307", "")
    return " ".join(text.translate(str.maketrans("’‘–—", "''--", "\u200b")).split())


def evidence(source, url):
    """Consider visible text and selected live banner fields from client-rendered pages."""
    doc = parser.fromstring(source)
    host = urlsplit(url).hostname
    snippets = []
    if host in {"www.maccosmetics.com.tr", "www.sportive.com.tr", "www.superstep.com.tr"}:
        # Extract only campaign fields seen in the published page, never an entire script.
        raw = html.unescape(source).replace('\\"', '"')
        for value in re.findall(r'"(?:mobile_text|desktop_text|description|description_html)"\s*:\s*"([^"]+)"', raw):
            value = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), value)
            snippets.append(re.sub(r"<[^>]*>", " ", value))
    for el in doc.xpath("//head|//script|//style|//noscript|//template|//*[@hidden]"):
        el.drop_tree()
    visible = " ".join(doc.itertext())
    if len(visible.strip()) < 100:
        return ""
    text = normalize(visible + " " + " ".join(snippets))
    # SuperStep presents both tab labels before the list of active promotions.
    text = re.sub(r"aktif kampanyalar (?:geçmiş|sona eren|tamamlanan) kampanyalar\b", " ", text)
    return re.split(r"\b(?:geçmiş kampanyalar|sona eren kampanyalar|tamamlanan kampanyalar)\b", text)[0]


def confirmed(record, text):
    # Each pipe-separated fragment must match, including dates/restrictions where supplied.
    terms = [normalize(term) for term in record.get("proof", "").split("|") if term.strip()]
    if not terms or not all(re.search(r"(?<!\d)" + re.escape(term) + r"(?!\d)", text)
                            for term in terms):
        return False
    if record["kind"] == "code":
        code = normalize(record.get("code", ""))
        return bool(code and any(re.search(r"(?<!\w)" + re.escape(code) + r"(?!\w)", term)
                                 for term in terms))
    return True


def fetch(url):
    target = urlsplit(url)
    if target.scheme != "https" or not target.hostname:
        raise ValueError("invalid source")
    with requests.get(url, timeout=(5, 14), stream=True) as response:
        response.raise_for_status()
        final = urlsplit(response.url)
        if (final.scheme != "https" or
                final.hostname.removeprefix("www.") != target.hostname.removeprefix("www.") or
                final.path.rstrip("/") != target.path.rstrip("/")):
            raise ValueError("source moved")
        body = bytearray()
        for chunk in response.iter_content(65536):
            body.extend(chunk)
            if len(body) > MAX_SIZE:
                raise ValueError("large page")
    return evidence(body.decode("utf-8", errors="replace"), url)


def check_source(group):
    url, rows = group
    try:
        text = fetch(url)
    except (requests.RequestException, ValueError, etree.ParserError) as exc:
        print(f"{url}: {str(exc)[:120]}")
        return set()
    return {row["id"] for row in rows if confirmed(row, text)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Check sources without updating timestamps")
    cli.add_argument("--priority", action="store_true")
    args = cli.parse_args()
    records = json.loads(DATA.read_text(encoding="utf-8"))
    priority = json.loads(DATA.with_name("priority.json").read_text(encoding="utf-8"))
    now = datetime.now(TR).replace(microsecond=0)
    today = now.date().isoformat()
    groups = defaultdict(list)
    for row in records:
        if args.priority and not any(b in priority for b in [row["brand"], *row.get("alsoAt", [])]):
            continue
        if row.get("endTime") and row["end"] == today and now.strftime("%H:%M") >= row["endTime"]:
            continue
        if row.get("proof") and row.get("start", today) <= today <= row.get("end", today):
            groups[row["url"]].append(row)
    with ThreadPoolExecutor(max_workers=5) as pool:
        verified = set().union(*pool.map(check_source, groups.items()))
    for rows in groups.values():
        for row in rows:
            if row["id"] in verified:
                row["checked"] = now.isoformat()
            else:
                print(f'{row["id"]}: not confirmed, keeping previous timestamp')
    print(f"Confirmed {len(verified)}/{sum(map(len, groups.values()))} promotions on {len(groups)} pages.")
    if verified and not args.check:
        with NamedTemporaryFile("w", encoding="utf-8", dir=DATA.parent, delete=False, newline="\n") as tmp:
            json.dump(records, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
        os.replace(tmp.name, DATA)


if __name__ == "__main__":
    main()
