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
    if "thumb" in item:
        assert (dist/"thumbs"/item["thumb"]).stat().st_size>150
    assert urlsplit(item["url"]).scheme=="https"
for brand in ["Zara","Sephora","Swarovski","Bershka","Pull&Bear","Stradivarius","Beymen"]:
    if not any(i['brand']==brand for i in items):
        print(f"::warning::Review current offers from {brand}")
for k in ["product","offer","code"]:
    print(k, sum(x['kind']==k for x in items))
assert (dist/"app-512.png").exists()

