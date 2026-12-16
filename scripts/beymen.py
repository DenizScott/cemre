"""Read public Beymen listings and keep each label separate from the storefront."""
import json
import re
import time
from collections import deque
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

import requests
from lxml import etree, html

DATA = Path(__file__).resolve().parents[1] / "data"
BASE = "https://www.beymen.com/tr/"
PRICE = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{2}))?\s*(?:TL|₺)(?!\w)")


def item_number(url):
    p = urlsplit(url)
    match = re.fullmatch(r"/tr/p_[^/]+_(\d+)/?", p.path)
    if p.scheme == "https" and p.netloc == "www.beymen.com" and match:
        return match[1]


def photo_url(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.netloc == "cdn.beymen.com" and "/productimages/" in p.path


def amounts(text):
    """Do not mistake a quantity offer or a loyalty reward for the single-unit price."""
    if re.search(r"tükendi|stokta yok|gelince haber|stokta kalmadı", text, re.I):
        return
    line = re.split(r"\b\d+\s*(?:ve üzeri|adet|ürün|al\b)|\bThe One\b", text, flags=re.I)[0]
    prices = [float(tl.replace(".", "") + "." + (kr or "00")) for tl, kr in PRICE.findall(line)]
    if len(prices) != 2 or not (0 < prices[1] < prices[0]):
        return
    if re.search(r"(?:üyeler|kart|kupon|koduyla|üzeri|ikinci|hediye|taksit)", line, re.I):
        return
    return prices[0], prices[1], "Sepette" if re.search("sepette", line, re.I) else ""


def text(node):
    return " ".join(" ".join(node.itertext()).split())


def listing(doc, category):
    for heading in doc.xpath("//h3[.//a[contains(@href,'/p_')]]"):
        anchors = heading.xpath(".//a[@href]")
        if len(anchors) != 2:
            continue
        brand, title = map(text, anchors)
        link = urljoin(BASE, anchors[-1].get("href")).split("?")[0].split("#")[0]
        number = item_number(link)
        if not number or not title or not brand:
            continue
        for card in heading.iterancestors():
            paths = card.xpath(".//a[contains(@href,'/p_')]/@href")
            if any(item_number(urljoin(BASE, p)) != number for p in paths):
                break
            photos = card.xpath(".//img/@data-src | .//img/@src")
            image = next((urljoin(BASE, p) for p in photos if photo_url(urljoin(BASE, p))), None)
            if not image:
                continue
            card_text = text(card)
            if re.search(r"tükendi|stokta yok|gelince haber|stokta kalmadı", card_text, re.I):
                break
            result = amounts(card_text.split(title, 1)[-1])
            if result:
                old, price, detail = result
                yield dict(store="Beymen", brand=brand, title=title, old=old, price=price,
                           url=link, image=image, category=category, details=detail)
            break


def next_page(doc, slug, page):
    for href in doc.xpath("//a[contains(@href,'sayfa=')]/@href | //link[@rel='next']/@href"):
        target = urlsplit(urljoin(BASE + slug, href))
        if (target.netloc == "www.beymen.com" and target.path == "/tr/" + slug
                and parse_qs(target.query) == {"sayfa": [str(page + 1)]}):
            return page + 1


def collect(sections, progress, get, seconds=150, pause=1):
    # Visit each department once before going deeper into a large category.
    queue = deque(sections)
    stop = time.monotonic() + seconds
    seen = set()
    while queue and time.monotonic() < stop:
        slug = queue.popleft()
        page = progress.get(slug, 1)
        url = BASE + slug + (f"?sayfa={page}" if page > 1 else "")
        try:
            res = get(url, timeout=(5, 12), allow_redirects=False)
            if res.status_code in (403, 429, 401) or res.status_code >= 500:
                print("Beymen katalog kontrolü durdu:", res.status_code)
                return
            if res.status_code == 200:
                if b"Incapsula incident" in res.content or b"Request blocked" in res.content:
                    print("Beymen katalog erişimi kısıtlı")
                    return
                doc = html.fromstring(res.content.decode("utf8", "replace"))
                for row in listing(doc, sections[slug]):
                    number = item_number(row["url"])
                    if number not in seen:
                        seen.add(number)
                        yield row
                more = next_page(doc, slug, page)
                if more:
                    progress[slug] = more
                    queue.append(slug)
                elif doc.xpath("//h3//a[contains(@href,'/p_')]"):
                    progress.pop(slug, None)
            elif res.status_code in (404, 410):
                progress.pop(slug, None)
        except (requests.RequestException, etree.ParserError, ValueError) as error:
            print("Beymen katalog kontrolü:", type(error).__name__)
            return
        if queue:
            time.sleep(pause)


def scan():
    sections = json.loads((DATA / "beymen.json").read_text(encoding="utf8"))
    state = DATA / "beymen_pages.json"
    progress = json.loads(state.read_text(encoding="utf8"))
    with requests.Session() as session:
        rows = list(collect(sections, progress, session.get))
    if progress != json.loads(state.read_text(encoding="utf8")):
        state.write_text(json.dumps(progress, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print("Beymen · marka sayısı", len({x["brand"] for x in rows}), "ürün", len(rows))
    return rows
