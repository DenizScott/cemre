"""Local regression test. Serve dist on loopback, block all external requests.
Run after the build with Python Playwright and an installed Chromium or Edge.
"""
import json
import hashlib
from datetime import datetime, timezone
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'dist'


class Static(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def translate_path(self, path):
        return super().translate_path(path.removeprefix('/cemre'))

    def log_message(self, *args):
        pass


def test_browser(browser, root, width):
    context = browser.new_context(viewport={'width': width, 'height': 760},
                                  locale='tr-TR', is_mobile=width < 800, has_touch=width < 800,
                                  service_workers='block', permissions=['clipboard-read','clipboard-write'])
    external = []
    errors = []
    def intercept(route):
        if route.request.url==root+"feed.json":
            return route.fulfill(json=fixture)
        if route.request.url.startswith(root+"thumbs/"):
            name=urlsplit(route.request.url).path.split('/')[-1]
            return route.fulfill(path=ROOT/"seed"/name, content_type="image/webp")
        if route.request.url.startswith(root):
            return route.continue_()
        external.append(route.request.url)
        route.fulfill(status=403, content_type='text/plain', body='Request blocked by security service')

    context.route('**/*', intercept)
    page = context.new_page()
    page.set_default_timeout(6000)
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    # Test the incident with a fixed, local dataset even after these offers expire.
    fixture=json.loads((SITE/'feed.json').read_text(encoding='utf-8'))
    references=json.loads((ROOT/'data/references.json').read_text(encoding='utf-8'))
    sample=json.loads((ROOT/'data/product_spotlight.json').read_text(encoding='utf-8'))
    items=[]
    for record in sample:
        meta=references.get(record['url'],{})
        if meta.get('sku') not in ['102175457_999','2770/151/330']:
            continue
        thumb=hashlib.sha256(record['image'].encode()).hexdigest()[:20]+'.webp'
        items.append({**record, **meta, "thumb":thumb, "checked":datetime.now(timezone.utc).isoformat()})
    fixture['items']=items
    item=next(x for x in items if x['sku']=='102175457_999')
    def view(product):
        page.goto(root+'indirimler/?id='+product['id'])
        page.locator('dialog .bottom .primary').wait_for()
        page.locator('dialog').evaluate('d=>Promise.all(d.getAnimations().map(a=>a.finished))')
        assert page.locator('dialog').evaluate('el=>el.scrollWidth<=el.clientWidth')
    view(item)
    assert not page.locator('a[href*="beymenclub.com"]').count()
    assert page.locator('dialog .fabric').is_visible()
    assert page.locator('dialog .copyShop').is_visible()
    assert page.locator('dialog .copyShop').evaluate('b=>b.getBoundingClientRect().bottom<=window.innerHeight+1')
    for i in range(6):
        page.locator('.detailPhoto img').evaluate('el=>el.decode()')
        assert page.locator('.lookCount').inner_text().strip()==f'{i+1} / 6'
        page.locator('.nextLook').click()
    page.locator('.copyShop').click()
    assert page.evaluate('navigator.clipboard.readText()')==item['sku']
    assert not external, external
    assert len(context.pages)==1
    with page.expect_popup() as newtab:
        page.locator('dialog .assist a[href*="www.beymen.com"]').click()
    dest = newtab.value
    dest.wait_for_load_state()
    assert 'blocked' in dest.locator('body').inner_text()
    assert external==[item['url']]
    dest.close()
    page.locator('.copyShop').click()
    assert page.evaluate('navigator.clipboard.readText()')==item['sku']
    assert len(context.pages)==1
    other=next(i for i in items if i.get('sku') and i['brand']=='Zara')
    view(other)
    assert page.locator('dialog a.primary').get_attribute('href')==other['url']
    page.locator('.toggleShop').click()
    page.reload()
    page.locator('.copyShop').click()
    assert page.evaluate('navigator.clipboard.readText()')==other['sku']
    page.locator('.toggleShop').click()
    assert page.locator('dialog a.primary').get_attribute('href')==other['url']
    assert not errors, errors
    assert external==[item['url']]
    print(width, 'PASS: gallery, SKU, explicit 403, retained product, store preference, reset')
    context.close()


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),Static) as server, sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(channel=os.environ.get('TEST_BROWSER'))
        try:
            for width in (320,390,1366):
                test_browser(browser, f'http://127.0.0.1:{server.server_port}/cemre/',width)
        finally:
            browser.close()
            server.shutdown()
