# VİTRİN

Mobil moda ve güzellik rehberi. Arama, seçili markalar, fiyat değişimleri, indirim kodları ve İstanbul mağaza rehberi içerir. Favoriler cihazda kalır.

## Yerel kontrol

Node 24 ve Python 3.12 kullanılır.

```sh
npm ci
python -m pip install -r requirements.txt
node scripts/thumbs.js
python scripts/feed.py
node scripts/check.mjs
npm run build
python scripts/validate.py
npm run preview
```

## Güncelleme

- GitHub Actions iki saatte bir öncelikli ürün ve kampanyaları, altı saatte bir genel listeleri, pazartesi ilk tam turda AVM dizinlerini kontrol eder. Elle çalıştırmak için Vitrin iş akışında all, priority, weekly veya publish seçilir.
- Ana sayfadaki marka sırası ve öncelikli kontroller data/priority.json dosyasını kullanır. Kampanya koşulları ile ürün listesi farklı sayfalardaysa editorial.json içinde url koşulları, shopUrl aynı alan adındaki ürün listesini gösterir.
- Bir kampanya birden fazla markada geçerliyse ilk markayı brand alanına, diğerlerini alsoAt listesine yaz. Böylece arama ve takip ekranlarında aynı fırsat bir kez görünür. Gün içinde sona eren kampanyalarda end tarihine ek olarak endTime alanına İstanbul saatini 10:00 biçiminde gir.
- scripts/products.py otomatik listeleri, product_spotlight.json ve product_manual.json içindeki tekil gözlemleri birleştirir. Fiyat geçmişi ve stok değişiklikleri products.json içinde saklanır. Aynı URL için kalıcı kimlik korunur.
- scripts/editorial.py, editorial.json kayıtlarında koşul metinlerini ve kuponu tekrar arar. proof alanı | ile ayrılmış tüm parçaların eşleşmesini gerektirir. Resmî duyuru sepette test anlamına gelmez.
- Son başarılı kontrolü geçiren ürünler 36 saat, bitiş tarihi olmayan kampanyalar 72 saat, tarihli kampanyalar en fazla yedi gün gösterilir. İlan edilen son gün Türkiye saatiyle esas alınır. Erişim başarısızlığı kontrol tarihini yenilemez.
- Yeni mağazalar için mall-brands.json eşlemelerini inceleyip scripts/malls.py ile kontrol et. Markanın AVM’de olması kampanyanın o şubede geçerli olduğunu göstermez.
- Ürün görselleri küçültülür. seed klasöründeki sınırlı sayıda küçük görsel, mağazanın görsel sunucusuna erişilemediğinde aynı görsel adresinin özet değeriyle eşlenir.
- Değişiklikler yalnızca veri ve derleme denetimleri sonrasında yayımlanır. Bir önceki dağıtım hata halinde canlı kalır. Geri alma için sorunlu değişikliği geri çevirip main dalında yeniden dağıt.

