"""Offline regression checks for store attribution, pricing, access denials and paging."""
from types import SimpleNamespace
import unittest

from lxml import html
import beymen
import products


def page(number, prices, next_link=""):
    link = f"/tr/p_ornek-elbise_{number}"
    return f"""<section><article><a href="{link}">
    <img data-src="https://cdn.beymen.com/productimages/{number}.jpg"></a>
    <h3><a href="/tr/ornek">Örnek</a> <a href="{link}">Elbise</a></h3>
    <div>{prices}</div></article>{next_link}</section>"""


class TestBeymen(unittest.TestCase):
    def test_quantity_is_not_a_single_item_price(self):
        self.assertEqual(beymen.amounts("1.000 TL 750,50 TL 3 ve Üzeri 450 TL"), (1000, 750.5, ""))
        self.assertEqual(beymen.amounts("2.000 TL Sepette 1.500 TL"), (2000, 1500, "Sepette"))
        for line in ("1.000 TL 2 ve üzeri 800 TL", "Tükendi 800 TL 200 TL",
                     "2.000 TL 850 TL 820 TL", "800 TL koduyla 500 TL", "500 TL 600 TL"):
            self.assertIsNone(beymen.amounts(line), line)

    def test_next_page_and_deduplication(self):
        pages = [page(7, "950 TL 800 TL", '<a href="?sayfa=2">İleri</a>'),
                 page(7, "950 TL 800 TL"), page(9, "1.450 TL 900 TL")]
        seen = []
        def get(url, **kwargs):
            seen.append(url)
            return SimpleNamespace(status_code=200, content=pages.pop(0).encode())
        progress = {}
        rows = list(beymen.collect({"outlet": "Moda", "ev": "Ev"}, progress, get, pause=0))
        self.assertEqual(seen, [beymen.BASE + p for p in ("outlet", "ev", "outlet?sayfa=2")])
        self.assertEqual([x["price"] for x in rows], [800, 900])
        self.assertTrue(all(x["store"]=="Beymen" and x["brand"]=="Örnek" for x in rows))
        self.assertEqual(progress, {})

    def test_keep_history_and_identity_on_new_slug(self):
        row = next(beymen.listing(html.fromstring(page(1, "899 TL 499 TL")), "Moda"))
        index = {}
        products.merge_beymen(index, [row])
        item = next(iter(index.values()))
        item["sku"] = "42"
        products.merge_beymen(index, [dict(row, url=beymen.BASE+"p_yeni-isim_1", price=399)])
        self.assertEqual(len(index), 1)
        current = index[item["id"]]
        self.assertEqual([x["price"] for x in current["history"]], [499,399])
        self.assertEqual(current["sku"], "42")
        self.assertEqual(current["firstSeen"], item["firstSeen"])

    def test_denial_stops_scan_and_keeps_cursor(self):
        for status in (403,429):
            calls = []
            def deny(url, **kwargs):
                calls.append(url)
                return SimpleNamespace(status_code=status)
            state = {"ev": 4}
            self.assertFalse(list(beymen.collect({"ev":"Ev","giyim":"Moda"}, state, deny, pause=0)))
            self.assertEqual(calls,[beymen.BASE+"ev?sayfa=4"])
            self.assertEqual(state, {"ev":4})
        self.assertFalse(beymen.item_number("https://example.org/tr/p_invalid_1"))
        self.assertFalse(beymen.photo_url("https://example.org/productimages/1.png"))


if __name__ == "__main__":
    unittest.main()
