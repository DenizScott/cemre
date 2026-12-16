import json
from pathlib import Path
from urllib.parse import urlsplit

dist=Path("dist")
for route in ["","indirimler",*["indirimler/"+name for name in ["urunler","kodlar","markalar","avmler","favoriler","kampanyalar"]]]:
    doc=(dist/route/"index.html").read_text("utf8")
    assert "noindex" in doc and "/cemre/assets/" in doc
items=json.loads((dist/"feed.json").read_text("utf8"))["items"]
assert items, "Empty feed"
for item in items:
    # Keep a usable in-site product card even if the merchant blocks direct access.
    assert "alternative" not in item
    if item.get("store",item["brand"])=="Beymen" and item["kind"]=="product":
        assert item.get("thumb") or item.get("sku"),item["id"]
    for name in item.get("views",[]):
        assert (dist/"looks"/name).is_file()
    if "thumb" in item:
        assert (dist/"thumbs"/item["thumb"]).stat().st_size>150
    assert urlsplit(item["url"]).scheme=="https"
links = json.loads(Path("data/links.json").read_text("utf8"))
for brand, shop in json.loads(Path("data/priority.json").read_text("utf8")).items():
    assert urlsplit(links[brand]).hostname == shop["host"], brand
    if not any(i['brand']==brand or i.get("store")==brand for i in items):
        print(f"::warning::Review current offers from {brand}")
for k in ["product","offer","code"]:
    print(k, sum(x['kind']==k for x in items))
assert (dist/"app-512.png").exists()
