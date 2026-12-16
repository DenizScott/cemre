"""Publish a minimal, validated snapshot. Never fabricate a new check date."""
import json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

def load(file):
    return json.loads(Path(file).read_text(encoding="utf-8-sig"))

def url(u):
    parts=urlsplit(u)
    return parts.scheme=='https' and parts.hostname and '.' in parts.hostname and not parts.username

def main():
    now=datetime.now(timezone(timedelta(hours=3)))
    stamp=now.isoformat(timespec="seconds")
    malls=load("data/malls.json")
    assert len(malls)==len(set(x["id"] for x in malls))==30
    assert all(url(m['url']) and (not m.get("offersUrl") or url(m["offersUrl"])) and m['brands'] for m in malls)
    rows=load("data/products.json")+load("data/editorial.json")
    thumbs=load("public/thumbs/list.json") if Path("public/thumbs/list.json").exists() else {}
    links=load("data/links.json")
    assert all(url(link) for link in links.values())
    references=load("data/references.json")
    seen=set()
    items=[]
    for raw in rows:
        x={k:v for k,v in raw.items() if k in set("id brand store title details price old kind image channel category url sku sizes color history checked start end code label status firstSeen restocked".split())}
        k=x["id"]
        assert k not in seen and x['brand'] and x['title'] and url(x['url']), k
        seen.add(k)
        checked=datetime.fromisoformat(x['checked'])
        assert checked.tzinfo and x['kind'] in ('product','offer','code'), k
        if x.get("end") and x["end"]<stamp[:10]: continue
        if "endTime" in raw:
            assert re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", raw["endTime"]), k
            if now >= datetime.fromisoformat(f'{x["end"]}T{raw["endTime"]}:00+03:00'):
                continue
            x["endTime"] = raw["endTime"]
        if x.get('start') and x["start"]>stamp[:10]:continue
        if checked-now>timedelta(minutes=10): continue
        delta=36 if x['kind']=='product' else 168 if x.get('end') else 72
        if now-checked >= timedelta(hours=delta):continue
        if "alsoAt" in raw:
            names = raw["alsoAt"]
            assert x["kind"] == "offer" and isinstance(names, list) and all(isinstance(s, str) and s.strip() for s in names), k
            assert len(set([x["brand"], *names])) == len(names) + 1, k
            x["alsoAt"] = names
        if "shopUrl" in raw:
            # Verify terms on the official source, but send shoppers to eligible products.
            target = raw["shopUrl"]
            assert x["kind"] == "offer" and url(target) and urlsplit(target).hostname == urlsplit(x["url"]).hostname, k
            x["shopUrl"] = target
        if x['kind']=='product':
            if x.get("store") == "Beymen":
                assert urlsplit(x['url']).hostname == "www.beymen.com" and x.get("image"), k
                assert urlsplit(x['image']).hostname == "cdn.beymen.com", k
            assert x['old']>x['price']>0 and (not x.get('image') or url(x['image'])), k
            ref=references.get(x['url'], {})
            if ref.get("sku"):
                x["sku"]=ref["sku"]
            if ref.get("summary"):
                x["details"]=ref["summary"]
                x["fabric"]=ref["fabric"]
            if ref.get("views"):
                assert all(re.fullmatch(r"[0-9-]+[.]webp", v) and Path("public/looks",v).is_file() for v in ref["views"])
                x["views"]=ref["views"]
            if k in thumbs and Path("public/thumbs",thumbs[k]).exists():x['thumb']=thumbs[k]
        if x['kind']=='code':
            assert x['code'].strip() and x.get('status','official') in ('official','verified','unverified'), k
        items.append(x)
    stats=Counter(i['kind'] for i in items)
    print(stamp, len(malls), "AVM",len(set(i['brand'] for i in items)),"fırsat markası",stats)
    out=Path('public/feed.json')
    out.write_text(json.dumps(dict(items=items,links=links,malls=malls,updated=stamp),ensure_ascii=False,separators=(',',':')),encoding='utf8')

if __name__=="__main__":main()

