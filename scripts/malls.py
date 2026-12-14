"""Refresh the reviewed shop inventory from official Istanbul mall directories.

Run from the repository root: python scripts/malls.py [--dry-run] [--only akasya].
malls.json contains both source URLs and the last snapshot. mall-brands.json
maps approved display names to aliases and excludes reviewed unrelated tenants.
New names are printed for editorial review, never published on an automatic guess.
"""

import argparse
import json
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import requests
from lxml import html

DATA = Path(__file__).resolve().parents[1] / "data"
SNAPSHOT = DATA / "malls.json"
TR = timezone(timedelta(hours=3))

# Select store labels only. Floor, category and campaign labels are not tenants.
STORE_GRID = '//h3[contains(@class,"fw-bold")]'
INFOBOX = '//div[contains(@class,"fontsize15 black")]'
STORE_CARD = '//h2[contains(@class,"name copy")]'
SELECTORS = {
    "zorlu": '//li[@data-title]/@data-title',
    "istinye-park": '//a[contains(@class,"group")]//h2',
    "kanyon": '//span[@class="store-name"]',
    "akmerkez": '//a[contains(@class,"home-brand-item")]//h2',
    "forum-istanbul": '//h3[@class="storecard-title"]',
    "marmara-forum": '//p[@class="name"]',
    "capitol": '//h3[@class="store-name"]',
    "palladium-atasehir": '//h2[contains(@class,"tg-item-title")]',
    "buyaka": '//button//div[contains(@class,"title d-none")]',
    "hilltown-kucukyali": INFOBOX,
    "maltepe-park": INFOBOX,
    "viaport-asya": '//li[not(.//span[contains(@class,"yakinda")])]//h3[@class="magaza-ad"]',
    "optimum-istanbul": INFOBOX,
    "watergarden": STORE_GRID,
    "meydan-istanbul": STORE_CARD,
    "citys-nisantasi": STORE_CARD,
    "aqua-florya": '//div[contains(@class,"box-company__title")]',
    "212-outlet": '//h3[contains(@class,"card-title")]',
    "ozdilekpark-istanbul": '//div[contains(@class,"anasayfa_magazalar-type1-sag-box-text")]//h3',
    "trump": '//div[@class="item"]//a[starts-with(@href,"/magazalar/")]',
    "galataport": '//div[@class="restaurants-main-card-left"]/img/@alt',
    "capacity": '//p[@class="storeTitle"]',
}


def key(label):
    normalized = unicodedata.normalize("NFKD", label.casefold().replace("ı", "i"))
    return "".join(c for c in normalized if c.isalnum())


def vocabulary():
    source = json.loads((DATA / "mall-brands.json").read_text("utf8"))
    approved = {}
    for brand, aliases in source["brands"].items():
        for label in [brand, *aliases]:
            if approved.setdefault(key(label), brand) != brand:
                raise ValueError(f"Çakışan ad: {label}")
    excluded = {key(s) for s in source["ignored"]}
    if excluded.intersection(approved):
        raise ValueError("Kabul ve hariç listeleri çakışıyor")
    return approved, excluded


def text(item):
    return " ".join((item if isinstance(item, str) else item.text_content()).split())


def labels(slug, raw):
    if slug == "vadistanbul":
        stores = json.JSONDecoder().raw_decode(raw.split("var stores = ", 1)[1].lstrip())[0]
        result = []
        for store in stores:
            if store.get("store_is_soon"):
                continue
            name = store["store_name"]
            if key(name) == "karaca" and any(
                "giyim" in c["store_category_name_tr"].lower() for c in store["store_categories"]
            ):
                name = "Çift Geyik Karaca"
            result.append(name)
        return result
    if slug == "akbati":
        return re.findall(r"\bname:\s*'((?:\\'|[^'])*)',\s*category:", raw)
    if slug == "marmara-park":
        # This mall publishes the complete store catalogue in its shops sitemap.
        return [unquote(s).replace("-", " ") for s in re.findall(
            r"<loc>https://www\.marmarapark\.com/magazalar/([^/]+)/</loc>", raw
        )]
    doc = html.fromstring(raw)
    if slug == "akasya":
        return [s.split(" ## ")[0] for s in doc.xpath("//@data-id") if " ## " in s]
    if slug in ("mall-of-istanbul", "metropol-istanbul"):
        # Kafkas and Karaca also have unrelated namesakes selling food or homeware.
        categories = {node.get("data-category-id"): text(node) for node in doc.xpath("//*[@data-category-id]")}
        result = []
        for item in doc.xpath("//*[@data-categories and .//h3]"):
            name = text(item.xpath(".//h3")[0])
            types = " ".join(categories.get(k, "") for k in item.get("data-categories").split())
            if key(name) == "kafkas" and "yeme" in key(types):
                continue
            if key(name) == "karaca" and "giyim" in key(types):
                name = "Çift Geyik Karaca"
            result.append(name)
        return result
    if slug in ("emaar", "cevahir"):
        # These two directories sometimes require manual verification. Use only
        # visible store labels, never an error page or an entire navigation menu.
        return [text(node) for node in doc.xpath("//h2|//h3|//h4|//h5|//a|//li|//span|//p")]
    return [text(node) for node in doc.xpath(SELECTORS[slug])]


def pages(mall, fetch):
    slug, url = mall["id"], mall["url"]
    if slug == "marmara-park":
        index = fetch(urljoin(url, "/sitemap.xml"))
        path = html.fromstring(index.encode("utf8")).xpath('//loc[contains(., "sitemap=shops")]/text()')[0]
        if urlsplit(path).netloc != urlsplit(url).netloc:
            raise ValueError("Beklenmeyen dizin bağlantısı")
        yield fetch(path)
        return
    if slug == "galataport":
        for page in range(12):
            payload = dict(workplaceType=2, categoryId=0, searchKeyword="", pageIndex=page,
                           pageSize=100, selectedOrderType="asc")
            raw = fetch(urljoin(url, "/content/workplaces"), payload)
            if page and not raw.strip():
                return
            yield raw
            if len(labels(slug, raw)) < payload["pageSize"]:
                return
        raise ValueError("Galataport son sayfaya ulaşılamadı")

    first = fetch(url)
    yield first
    if slug in ("forum-istanbul", "capitol"):
        links = html.fromstring(first).xpath('//a[contains(@href, "page=")]/@href')
        last = max(int(m) for link in links for m in re.findall(r"[?&]page=(\d+)", link))
        if not 2 <= last <= 60:
            raise ValueError("Dizin sayfa sayısı doğrulanamadı")
        for page in range(2, last + 1):
            query = (f"?page={page}&category=all&floor=all" if slug == "forum-istanbul"
                     else f"?store-name=&categories=&floors=&page={page}")
            yield fetch(url + query)
    elif slug == "marmara-forum":
        for page in range(2, 40):
            endpoint = f"/Alisveris/_Magazalar?page={page}&MagazaAdi=&KatId=&KatNo=&HangiSayfa=alisveris"
            raw = fetch(urljoin(url, endpoint))
            if not labels(slug, raw) and 'class="warning"' in raw:
                return
            yield raw
            if "ToplamKayitSon" in raw:
                return
        raise ValueError("Marmara Forum son sayfaya ulaşılamadı")


def directory(mall):
    slug = mall["id"]
    with requests.Session() as session:
        def fetch(url, data=None):
            method = "GET" if data is None else "POST"
            response = session.request(method, url, data=data, timeout=(8, 30))
            response.raise_for_status()
            encoding = "cp1254" if slug == "trump" else "utf8"
            return response.content.decode(encoding, "replace")

        def polite_fetch(url, data=None):
            nonlocal count
            if count:
                time.sleep(0.7)
            count += 1
            return fetch(url, data)

        count = 0
        observed = set()
        for raw in pages(mall, polite_fetch):
            batch = {text(s) for s in labels(slug, raw) if text(s)}
            if not batch.difference(observed):
                raise ValueError("Boş veya tekrarlanan mağaza sayfası")
            observed.update(batch)
        return observed


def refresh(mall, approved, ignored):
    slug = mall["id"]
    old = set(mall["brands"])
    try:
        found = directory(mall)
        brands = {approved[key(s)] for s in found if key(s) in approved}
        if len(brands) < max(5, 0.9 * len(old)) or len(old - brands) > max(3, len(old) // 10):
            raise ValueError(f"Eksik liste ({len(brands)}/{len(old)})")
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError,
            html.etree.ParserError) as exc:
        # An inaccessible directory must neither delete stores nor reset checked.
        return {**mall, "status": "partial" if old else "blocked"}, str(exc)

    unknown = sorted(s for s in found if key(s) not in approved and key(s) not in ignored)
    manual = slug in ("emaar", "cevahir")
    if manual or unknown:
        brands.update(old)
    result = {**mall, "brands": sorted(brands, key=key),
              "status": "partial" if unknown or manual else "ok",
              "checked": datetime.now(TR).replace(microsecond=0).isoformat()}
    if manual:
        return result, "Dizini web üzerinden ayrıca doğrula"
    return result, "Yeni adlar: " + ", ".join(unknown[:30]) if unknown else ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only", nargs="+", metavar="AVM")
    args = parser.parse_args()
    malls = json.loads(SNAPSHOT.read_text("utf8"))
    approved, ignored = vocabulary()
    subset = set(args.only or (m["id"] for m in malls))
    if subset - {m["id"] for m in malls}:
        parser.error("Bilinmeyen AVM kimliği")
    selected = [m for m in malls if m["id"] in subset]
    with ThreadPoolExecutor(max_workers=6) as pool:
        updates = {}
        for mall, message in pool.map(lambda m: refresh(m, approved, ignored), selected):
            updates[mall["id"]] = mall
            print(mall["id"], mall["status"], len(mall["brands"]), message, flush=True)
    if not args.dry_run:
        result = [updates.get(m["id"], m) for m in malls]
        tmp = SNAPSHOT.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf8")
        tmp.replace(SNAPSHOT)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    main()

