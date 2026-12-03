# E-posta şablonları

Mükellefe giden her e-posta **taslaktır**; kullanıcı okuyup kendisi gönderir. Panelin "Hatırlatma metni" düğmesi evrak metinlerini birebir aynı kurallarla üretir (`panel/index.html` → `hatirlatmaMetni`).

Değişkenler: `{donem}` = "Kasım 2026" gibi dönem adı; `{liste}` = bekleyen belgeler, her biri `- ` ile başlayan satır; `{imza}` = `ayarlar/genel.imza`; `{ek}` = mükellefin aynı döneme ait en yakın son günlü açık beyannamesi varsa ` {baslik} son günü {uzun tarih} olduğundan` (baştaki boşluk dahil), yoksa boş.

## Evrak hatırlatması

**Konu:** `{donem} belgeleri hk.` — 2. ve 3. hatırlatmada sonuna ` (2. hatırlatma)` / ` (3. hatırlatma)`.

**1. hatırlatma** (`hatirlatma` = 0)

```
Merhaba,

{donem} dönemi kayıtlarını tamamlayabilmemiz için aşağıdaki belgelere ihtiyacımız var:

{liste}

Mümkünse {bir sonraki iş günü, uzun} gününe kadar iletebilir misiniz?

Teşekkürler,
{imza}
```

**2. hatırlatma** (`hatirlatma` = 1)

```
Merhaba,

{donem} dönemine ait aşağıdaki belgeler henüz elimize ulaşmadı.{ek} en kısa sürede iletebilir misiniz?

{liste}

Teşekkürler,
{imza}
```

**3. hatırlatma** (`hatirlatma` ≥ 2)

```
Merhaba,

{donem} dönemine ait aşağıdaki belgeleri hâlâ bekliyoruz.{ek} bu hafta içinde ulaşmazsa beyannamenin süresinde hazırlanması zorlaşacak. Bir sorun varsa lütfen arayın, birlikte çözelim.

{liste}

Teşekkürler,
{imza}
```

## Ödeme hatırlatması (müşavirlik ücreti)

**Konu:** `{aciklama} ödemesi hk.`

```
Merhaba,

{vade, uzun} vadeli {aciklama} ödemesi henüz hesabımıza geçmemiş görünüyor. Ödemeyi yaptıysanız bu e-postayı dikkate almayın; değilse en kısa sürede yapabilir misiniz?

Teşekkürler,
{imza}
```

Tutar yalnız kullanıcı isterse eklenir.

## Haftalık özet (yalnız kullanıcının kendi adresine)

**Konu:** `Haftalık iş özeti — {pazartesi tarihi}`

```
{brifing metni}

Geçen hafta tamamlanan: {n} iş
Panel: {panel linki}
```
