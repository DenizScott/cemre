"""Update real Turkish product listings and preserve last observed prices on failure."""
import argparse
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

import requests
from lxml import html
import beymen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "products.json"
TR = timezone(timedelta(hours=3))
NOW = datetime.now(TR).replace(microsecond=0)
FASHION, BEAUTY, SHOES, ACCESSORIES = "Moda", "Güzellik", "Ayakkabı", "Aksesuar"


def number_tr(raw):
    return float(raw.replace(".", "").replace(",", "."))


def clean(raw):
    return " ".join(str(raw).split())


def classify(brand, category, title):
    if brand == "Skechers" and re.search(r"eşofman|pantolon|sweatshirt|tişört|yağmurluk|mont\b", title, re.I):
        return FASHION
    if category == FASHION:
        if re.search(r"\b(?:ayakkabı|terlik|bot|çizme|sandalet|sneaker)\b", title, re.I):
            return SHOES
        if re.search(r"\b(?:çanta|kolye|küpe|bileklik|kemer|gözlük|şapka)\b", title, re.I):
            return ACCESSORIES
    return category


def product(brand, category, title, old, new, url, image, **extra):
    category = classify(brand, category, str(title))
    key = hashlib.sha256(url.encode()).hexdigest()[:14]
    brand = {"ARİUL": "Ariul", "Maybelline": "Maybelline New York", "Loreal Paris": "L’Oréal Paris",
             "Loreal Paris Makeup": "L’Oréal Paris", "SHISEIDO": "Shiseido"}.get(brand, brand)
    return dict(id="p-" + key, brand=brand, kind="product", category=category, title=clean(title),
                price=round(float(new), 2), old=round(float(old), 2), url=url,
                image=image, checked=NOW.isoformat(), channel="Online",
                **{k: v for k, v in extra.items() if v})


def cards(doc, class_fragment):
    return doc.xpath(".//*[contains(@class, $name)]", name=class_fragment)


def defacto(doc, url):
    for card in cards(doc, 'product-card'):
        if not card.get('data-documents'):
            continue
        item = json.loads(card.get("data-documents"))
        if not item.get('Name') or item.get('Stock') is None:
            continue
        old = item['Price']
        price = item['CampaignDiscountedPrice'] or item['DiscountedPrice']
        if not 0 < price < old:
            continue
        link = card.xpath('.//a/@href')[0]
        images = card.xpath('.//img/@data-src') or card.xpath('.//img/@src')
        if link.startswith('/') and images:
            yield product("DeFacto", FASHION, item['Name'], old, price, urljoin(url, link),
                          images[0], color=item.get('ColorName'), soldOut=item['Stock']==0,
                          details=(item.get('CampaignBadge') or {}).get('CampaignDescription'))


def penti(doc, url):
    for card in cards(doc, 'prd js-product-item-counter'):
        price = cards(card, 'prd-price ')
        if not price:
            continue
        amounts = re.findall(r"₺\s*([\d.,]+)", price[0].text_content())
        if len(amounts) != 2:
            continue
        img = card.xpath('.//img[@data-src]')[0]
        if "Çocuk" in img.get('title', ''):
            continue
        yield product("Penti", FASHION, img.get("title"), *map(number_tr, amounts),
                      urljoin(url, card.xpath('.//a/@href')[0]), img.get("data-src"))


def ipekyol(doc, url):
    payload = json.loads(doc.xpath("//script[@id='__NEXT_DATA__']/text()")[0])
    for item in payload['props']['pageProps']['data']['response']['products']:
        if item['salesPrice'] >= item['basePrice']:
            continue
        sizes = [v['stockTypeValues'][0]['name'] for v in item['barcodes']
                 if item['stocksByBarcode'].get(str(v['id']), 0) > 0 and v.get('stockTypeValues')]
        if not item.get('stocksByBarcode'):
            continue
        path = "/urun/" + item['routePath']
        src = doc.xpath("//a[@href=$url]/ancestor::li[1]//img/@src", url=path)
        if not src:
            continue
        yield product(item['brand']['name'], FASHION, item['name'], item['basePrice'],
                      item['salesPrice'], urljoin(url, path), src[0],
                      sizes=sorted(sizes), color=item.get("shortName"), soldOut=not any(item["stocksByBarcode"].values()))


def superstep(doc, url):
    for js in doc.xpath('//script/text()'):
        if not js.startswith("self.__next_f.push(") or len(js) < 100000:
            continue
        fragment = json.JSONDecoder().raw_decode(js, len("self.__next_f.push("))[0][1]
        pos = fragment.find('"products":[')
        if pos == -1:
            continue
        for item in json.JSONDecoder().raw_decode(fragment, pos+11)[0]:
            attrs = item['attributes']
            title = item["name"]
            if re.search("Erkek|Çocuk|Bebek", title):
                continue
            brand = attrs['integration_alt_marka'].title().replace(" Mc ", " MC ")
            brand = {"Asics": "ASICS", "Adidas": "adidas", "Ugg": "UGG", "Mc Kinley": "McKINLEY"}.get(brand, brand)
            category = (SHOES if re.search(r"ayakkabı|sneaker|terlik|bot\b|sandalet", title, re.I)
                        else ACCESSORIES if re.search("çanta|şapka", title, re.I) else FASHION)
            price = item['price']
            old = item.get('price_extra_field', {}).get('previous_price') or item['retail_price']
            yield product(brand, category, re.sub("^"+re.escape(brand)+r"\s+", "", title, flags=re.I),
                          old, price, urljoin(url, item['absolute_url']), item['productimage_set'][0]['image'],
                          details="Satıcı: SuperStep", soldOut=not item["in_stock"])


def skechers(doc, url):
    for card in cards(doc, 'cl-product-box '):
        if not cards(card, 'cl-product-old-price'):
            continue
        amounts = re.findall(r"([\d.,]+)\s*TL", " ".join(card.itertext()))
        if len(amounts) != 2:
            continue
        img = card.xpath('.//img[@data-src]')[0]
        title = img.get('alt')
        if "Kadın" not in title:
            continue
        sizes = re.search(r"Stoktaki Bedenler:\s*([\d., ]+)", clean(card.text_content()))
        yield product("Skechers", SHOES, re.sub(r" \d{5,6}\w* \w+$", "", title),
                      *map(number_tr, amounts), urljoin(url, card.xpath('.//a/@href')[0]), img.get('data-src'),
                      sizes=[s.strip() for s in sizes[1].split(",")] if sizes else None)


def derimod(doc, url):
    for card in cards(doc, "product-grid-item__inner"):
        link = cards(card, "product-grid-item__price")[0]
        amounts = re.findall(r"([\d,]+\.\d\d)\s*TL", link.text_content())
        if len(amounts) != 2:
            continue
        img = card.xpath('.//img[@src]')[0]
        yield product("Derimod", ACCESSORIES if "canta" in url else SHOES, img.get("alt"),
                      *(float(a.replace(",", "")) for a in amounts), urljoin(url, link.get("href")),
                      urljoin(url, img.get('src')).replace('width=1024','width=480'))


def kiko(doc, url):
    for item in cards(doc, 'js-product-wrapper'):
        prices = item.xpath('.//pz-price/text()')
        img = item.xpath('.//img[@alt]')
        if len(prices) != 2 or not img:
            continue
        pic = img[0]
        yield product("KIKO Milano", BEAUTY, pic.get("alt"), *map(float, prices),
                      urljoin(url, item.get('data-url')), pic.get('data-src') or pic.get('src'))


def makyaj(doc, url):
    for item in cards(doc, "productCard_product_card"):
        prices = cards(item, "productCard_prices")
        if not prices or "SEPETE EKLE" not in item.text_content():
            continue
        amounts = re.findall(r"([\d.,]+)\s*TL", " ".join(prices[0].itertext()))
        if len(amounts) != 2:
            continue
        img_url = item.xpath('.//img/@src')[0]
        img_url = parse_qs(urlsplit(img_url).query).get("url", [img_url])[0]
        yield product(clean(cards(item, "productCard_brand")[0].text_content()), BEAUTY,
                      cards(item, "productCard_name__")[0].text_content(), *map(number_tr, amounts),
                      urljoin(url, item.xpath('.//a/@href')[0]), img_url, details="Satıcı: Makyaj Trendi")


def shopify(doc, url):
    is_aldo = 'aldoshoes' in url
    for pricing in cards(doc, 'price__sale'):
        amounts = re.findall(r"([\d.,]+)\s*TL", " ".join(pricing.itertext()))
        if len(amounts) < 2:
            continue
        card = next((a for a in pricing.iterancestors() if 'card' in a.get('class','').split()), None)
        if card is None:
            continue
        img = card.xpath(".//img[@alt]")
        links = card.xpath(".//a[starts-with(@href, '/products/')]/@href")
        if not links or not img:
            continue
        if is_aldo:
            image = img[0].get("src")
            title = clean(cards(card, "custom-card-title")[0].text_content())
            brand = 'ALDO'
        else:
            srcset = img[0].get("data-srcset", '').split(',')
            image = srcset[min(len(srcset)-1, 6)].strip().split(" ")[0]
            labels = card.xpath(".//a[contains(@href,'/collections/')]/text()")
            if not labels:
                continue
            brand = clean(labels[0])
            title = img[0].get("alt").removeprefix(brand).strip().split(" - ")[0]
        if not image:
            continue
        first, second = map(number_tr, amounts[:2])
        yield product(brand, ACCESSORIES if is_aldo else BEAUTY, title, max(first, second), min(first, second),
                      urljoin(url, links[0]), urljoin(url, image), details=None if is_aldo else "Satıcı: Justin Beauty")


def cosmetica(doc, url):
    for card in cards(doc, 'relative flex h-full w-full grow flex-col overflow-hidden'):
        amounts = re.findall(r"₺\s*([\d.]+)", card.text_content())
        img = card.xpath(".//img[starts-with(@src,'https://cdn.myikas.com/')]/@src")
        if len(amounts) != 2 or not img or 'Sepete Ekle' not in card.text_content():
            continue
        brand = clean(cards(card, 'text-left text-xs font-bold')[0].text_content())
        title = cards(card, 'mb-1 mt-0.5 text-left')[0].text_content().removeprefix(brand).strip()
        details = "Cosmetica üyelerine özel fiyat." if 'Üyelerine' in card.text_content() else "Satıcı: Cosmetica"
        yield product(brand, BEAUTY, title, *map(float, amounts), urljoin(url, card.xpath('.//a/@href')[0]),
                      img[0].replace("image_3840.webp", "image_540.webp"), details=details)


def eve(doc, url):
    for card in cards(doc, "card-product overflow-hidden"):
        price = cards(card, "hp-card-offer__price")
        if not price or "Sepete Ekle" not in card.text_content():
            continue
        values = cards(card, 'x-card-title')[0].xpath('.//span/text()')
        if len(values) < 2:
            continue
        amount = re.search(r"([\d.,]+)\s*TL", cards(card,'x-card-price')[0].text_content())
        if not amount:
            continue
        label = clean(cards(card, 'hp-card-offer__label')[0].text_content())
        sale = number_tr(clean(price[0].text_content()).replace(" TL", ""))
        img = card.xpath('.//img/@src')[0].replace("width=1500", "width=480")
        yield product(clean(values[0]), BEAUTY, values[1], number_tr(amount[1]), sale,
                      urljoin(url, card.xpath('.//a/@href')[0]), urljoin(url,img), details="Eve Shop • " + label)


PAGES = {
    'kiko3': (kiko, "https://www.kikomilano.com.tr/indirimli-urunler/"),
    'makyaj2': (makyaj, "https://www.makyajtrendi.com/kategori/makyaj-trendi-ozel-outlet-firsati-7327"),
    'ald2': (shopify, "https://www.aldoshoes.com.tr/collections/indirimli-kadin-aksesuarlar"),
    'ald': (shopify, "https://www.aldoshoes.com.tr/collections/indirimli-cantalar"),
    'orsa': (shopify, "https://justinbeauty.com/"),
    'or': (shopify, "https://justinbeauty.com/collections/cilt-bakimi"),
    'fresha': (cosmetica, "https://www.cosmetica.com.tr/"),
    'fresha2': (cosmetica, "https://www.cosmetica.com.tr/net-indirim"),
    'eveshop': (eve, "https://www.eveshop.com.tr/"),
    'tws2': (ipekyol, "https://www.twist.com.tr/indirim-50"),
    'super3': (superstep, "https://www.superstep.com.tr/indirim/?page=2"),
    'super4': (superstep, "https://www.superstep.com.tr/indirim/?page=3"),
    'defacto': (defacto, "https://www.defacto.com.tr/kadin-indirimli-urunler-listesi"),
    'ip2': (ipekyol, "https://www.ipekyol.com.tr/indirim-50"),
    'penti2': (penti, "https://www.penti.com/tr/c/indirimdekiler"),
    'superstep2': (superstep, "https://www.superstep.com.tr/indirim/"),
    'sneaker': (skechers, "https://www.skechers.com.tr/outlet-c-5"),
    'derimod': (derimod, "https://derimod.com.tr/collections/kadin-ayakkabi"),
    'deribags': (derimod, "https://derimod.com.tr/collections/kadin-canta-outlet"),
}


def fetch(name):
    parse, url = PAGES[name]
    result = []
    try:
        r = requests.get(url, timeout=(7, 20))
        r.raise_for_status()
        doc = html.fromstring(r.content.decode("utf-8", "replace"))
        for p in parse(doc, url):
            if not all(urlsplit(p[k]).scheme == "https" for k in ["url", "image"]):
                continue
            if not (0 < p["price"] < p["old"] and p["brand"] and p["title"] and p["title"] != 'None'):
                continue
            result.append(p)
        print(name, len(result), flush=True)
    except Exception as error:
        print(name, type(error).__name__, str(error)[:140], flush=True)
    return result


PRIORITY = json.loads(OUT.with_name("priority.json").read_text(encoding="utf-8"))


def catalog_products(node):
    """Iterate public Schema.org listings without interpreting unrelated page scripts."""
    if isinstance(node, list):
        for child in node:
            yield from catalog_products(child)
    elif isinstance(node, dict):
        if node.get('@type') == 'Product':
            yield node
        else:
            for key in ('@graph', 'itemListElement', 'item', 'mainEntity'):
                yield from catalog_products(node.get(key))


def schema_catalog(brand, doc, url):
    for text in doc.xpath("//script[@type='application/ld+json']/text()"):
        try:
            data = json.loads(text)
        except ValueError:
            continue
        for item in catalog_products(data):
            offers = item.get("offers")
            if isinstance(offers, list) and len(offers) == 1:
                offers = offers[0]
            if not isinstance(offers, dict) or offers.get("@type") != "Offer":
                continue
            if offers.get('priceCurrency') != 'TRY' or not offers.get('price'):
                continue
            specs = offers.get('priceSpecification') or []
            if isinstance(specs, dict):
                specs = [specs]
            # AggregateOffer spread can be caused by sizes or colors. Never use it as a discount.
            old = next((s['price'] for s in specs if isinstance(s, dict) and s.get('price')
                        and str(s.get('priceType')).endswith(('StrikethroughPrice', 'ListPrice'))
                        and s.get('priceCurrency', 'TRY') == 'TRY'), None)
            if not old or not item.get('name'):
                continue
            path = item.get('url') or offers.get('url')
            image = item.get('image')
            if isinstance(image, list) and image:
                image = image[0]
            if isinstance(image, dict):
                image = image.get('url')
            if not path or not image or not isinstance(image, str):
                continue
            link, photo = urljoin(url, path), urljoin(url, image)
            if urlsplit(link).hostname != PRIORITY[brand]["host"] or link == url or not link.startswith("https://"):
                continue
            if not photo.startswith("https://"):
                continue
            stock = str(offers.get("availability", "")).split("/")[-1]
            if stock not in ("InStock", "LimitedAvailability", "OutOfStock"):
                continue
            category = PRIORITY[brand]["category"]
            try:
                if 0 < float(offers["price"]) < float(old):
                    yield product(brand, category, item["name"], old, offers["price"], link,
                                  photo, soldOut=stock == "OutOfStock")
            except (TypeError, ValueError):
                continue


def primary_catalog(pair):
    brand, url = pair
    if urlsplit(url).hostname != PRIORITY[brand]["host"] or not url.startswith("https://"):
        return []
    try:
        response = requests.get(url, timeout=(6, 12))
        response.raise_for_status()
        doc = html.fromstring(response.content.decode("utf-8", "replace"))
        items = list(schema_catalog(brand, doc, url))
        print(brand, "katalog:", len(items) if items else "ayrıntılı fiyat bilgisi okunamadı")
        return items
    except (requests.RequestException, ValueError, TypeError) as error:
        print(brand, "katalog:", type(error).__name__, str(error)[:50])
        return []


def read_records(path):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else []


def observe(index, record):
    """Merge an actual observation. Absence from a category never implies stock loss."""
    row = dict(record)
    key = row.setdefault("id", "p-" + hashlib.sha256(row["url"].encode()).hexdigest()[:14])
    last = index.get(key, {})
    if last.get("checked", "") > row["checked"]:
        return
    row.setdefault("kind", "product")
    row.setdefault("channel", "Online")
    row["firstSeen"] = last.get("firstSeen", row.get("firstSeen", last.get("checked", row["checked"])))
    if last.get("restocked"):
        row["restocked"] = last["restocked"]
    if row.get('soldOut'):
        row["end"] = (datetime.fromisoformat(row["checked"]).date() - timedelta(days=1)).isoformat()
    elif last.get("soldOut"):
        row["restocked"] = row["checked"]
    history = list(last.get('history', row.get("history", [])))
    if not history or history[-1]['price'] != row["price"]:
        history.append({"date": row["checked"][:10], "price": row["price"]})
    row['history'] = history[-60:]
    index[key] = row


def merge_beymen(index, observations):
    existing = {beymen.item_number(p["url"]): p for p in index.values()
                if p.get("store") == "Beymen"}
    for raw in observations:
        number = beymen.item_number(raw["url"])
        if not number or not beymen.photo_url(raw["image"]):
            continue
        last = existing.get(number)
        data = dict(raw)
        if last:
            # The numeric product id is stable when a product slug changes.
            data["category"] = last["category"]
            if last.get("sku"):
                data["sku"] = last["sku"]
        row = product(new=data.pop("price"), **data)
        if last:
            row["id"] = last["id"]
        observe(index, row)
        existing[number] = index[row["id"]]


def recheck(item):
    """Only reaffirm previously published prices if both are still visible on the product page."""
    try:
        url = item['url']
        store = item.get("store", item["brand"])
        if store not in PRIORITY or urlsplit(url).hostname != PRIORITY[store]["host"]:
            return
        r = requests.get(url, timeout=(6, 12))
        r.raise_for_status()
        if urlsplit(r.url).path.rstrip('/') != urlsplit(url).path.rstrip('/'):
            return
        doc = html.fromstring(r.content.decode("utf-8", "replace"))
        for node in doc.xpath("//script|//style|//nav|//footer|//aside|//noscript"):
            node.drop_tree()
        body = clean(" ".join(doc.itertext()))
        prices = [number_tr(v) for v in re.findall(r'(?<![\d.])(\d{1,3}(?:\.\d{3})*(?:,\d\d)?|\d+(?:,\d\d)?)\s*(?:TL|₺)', body)]
        current = prices[:2]
        if sorted(current) != [item["price"], item["old"]]:
            return
        if not re.search(r"\b(?:sepete ekle|ekle|satın al)\b", body, re.I):
            return
        if re.search("tükendi|stokta (?:kalmadı|yok)|coming soon|bana bildir", body, re.I):
            return
        # An orderable item can return after an earlier sold-out observation.
        available = dict(item, checked=NOW.isoformat())
        if available.pop("soldOut", False):
            available.pop("end", None)
        return available
    except (requests.RequestException, TypeError, ValueError):
        return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--priority', action='store_true')
    parser.add_argument('--merge-only', action='store_true', help='Merge reviewed observations without a network scan')
    args = parser.parse_args()
    existing = read_records(OUT)
    indexed = {p["id"]: p for p in existing}
    for p in indexed.values():
        p["category"] = classify(p["brand"], p["category"], p["title"])
        p.setdefault("firstSeen", p['checked'])
    feeds = ["product_spotlight.json", "product_manual.json"]
    spotlight = [row for filename in feeds for row in read_records(OUT.with_name(filename))]
    by_url = {row['url']: row for row in sorted(spotlight, key=lambda x: x["checked"])}
    known = {p["url"]: p["id"] for p in existing}
    store_ids = {beymen.item_number(p["url"]): p["id"] for p in existing
                 if p.get("store") == "Beymen"}
    for url, row in by_url.items():
        if url in known:
            row['id'] = known[url]
        elif row.get("store") == "Beymen":
            number = beymen.item_number(url)
            if number:
                row["id"] = store_ids.setdefault(number, row["id"])
    for row in by_url.values():
        observe(indexed, row)
    confirmed = 0
    if not args.merge_only:
        confirmed = scan(indexed, by_url, args.priority)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(list(indexed.values()), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    os.replace(tmp, OUT)
    print("Ürün kontrolü", confirmed, "/", len(indexed))


def scan(indexed, by_url, priority):
    confirmed = 0
    with ThreadPoolExecutor(5) as pool:
        catalog = pool.submit(beymen.scan)
        # One product per store at a time, with no retries on denied requests.
        stores = {}
        for row in by_url.values():
            store = row.get("store", row["brand"])
            if store != "Beymen":
                stores.setdefault(store, []).append(row)
        def per_store(rows):
            # Rotate the starting point so a retired URL cannot block the whole selection.
            offset = int(NOW.timestamp() // 7200) % len(rows)
            rows = rows[offset:] + rows[:offset]
            answers = []
            for row in rows:
                result = recheck(row)
                if not result:
                    break
                answers.append(result)
            return answers
        for brand, checks in zip(stores, pool.map(per_store, stores.values())):
            print(brand, len(checks), "/", len(stores[brand]), flush=True)
            for row in checks:
                observe(indexed, row)
                confirmed += 1
        links = read_records(OUT.with_name("links.json"))
        unlisted = [(name, links[name]) for name, shop in PRIORITY.items()
                    if name != "Beymen" and name not in stores and name in links]
        for rows in pool.map(primary_catalog, unlisted):
            for row in rows:
                observe(indexed, row)
                confirmed += 1
        if not priority:
            for rows in pool.map(fetch, PAGES):
                for row in rows:
                    observe(indexed, row)
                    confirmed += 1
        rows = catalog.result()
        merge_beymen(indexed, rows)
        confirmed += len(rows)
    if not confirmed and not priority:
        sys.exit("Ürün güncellemesi başarısız. Mevcut kayıtlar korundu.")
    if priority and not confirmed:
        print("Öncelikli ürünler HTTP üzerinden doğrulanamadı. Son kontrol tarihleri korunuyor.")
    return confirmed


if __name__ == "__main__":
    main()

