---
name: sabah-brifingi
description: Paneldeki açık işlerden ve tahsilatlardan bugünün brifingini çıkarır (geciken, bugün, iç hedefi geçen, bu hafta, tahsilat), panele kaydeder; pazartesi haftalık özet e-postasını kullanıcının kendi adresine gönderir. 'Bugün ne var', 'sabah brifingi', 'bu hafta neler yetişmeli', 'haftalık özet' isteklerinde ve zamanlanmış sabah görevinde kullan.
---
# Sabah brifingi

## Sınıflar (motor ve panel aynı kuralı uygular)

Yalnız `durum == "bekliyor"` olan işler:

| Sınıf | Kural |
|---|---|
| GECİKEN | `son_gun` < bugün |
| BUGÜN | `son_gun` = bugün veya `ic_hedef` = bugün |
| DİKKAT | `ic_hedef` < bugün < `son_gun` (iç hedef kaçtı, son gün gelmedi) |
| BU HAFTA | (`ic_hedef` varsa o, yoksa `son_gun`) ≤ bugün + 7 |

Aynı mükellefin aynı gün beklenen evrakı tek satırda toplanır. Tahsilatta vadesi geçen ve 7 gün içinde vadesi gelen kalemlerin sayısı ve toplamı verilir.

## Adımlar

1. **Oku:** `db_query isler where durum == "bekliyor"` (limit 1000), `db_query tahsilat where durum == "acik"`, `db_get ayarlar/genel`. Ayın 20'sinden sonra `db_get plan/<gelecek ay>`.
2. **Dosyaya yaz:** Sorgu çıktısındaki belge satırlarını (her biri `{"id", "data", …}`) çalışma klasöründe `isler.jsonl` ve `tahsilat.jsonl` dosyalarına koy. Sarmalayıcı etiketleri ve bildirim metinlerini dosyaya alma. Bu dosyalar mükellef verisi içerir: depoya değil geçici klasöre yaz.
3. **Motoru çalıştır:**
   ```bash
   cd <eklenti>/motor
   python3 -m asistan brifing --bugun 2026-12-03 --isler isler.jsonl --tahsilat tahsilat.jsonl
   python3 -m asistan brifing --bugun 2026-12-03 --isler isler.jsonl --tahsilat tahsilat.jsonl --json
   ```
   İlk komut brifing metnini, ikincisi sayıları verir. Metnin ilk satırı tek başına okunur özet: `3 Aralık 2026 Perşembe · 1 geciken · 1 bugün · 4 bu hafta`. Sayılar iş sayısıdır; aynı gün beklenen evrak tek satırda toplandığı için satır sayısı daha az olabilir.
4. **Ekler** (metnin sonuna, gerekiyorsa):
   - Önümüzdeki 7 günde son günü olan beyanname varsa GİB/SGK süre uzatma araması; resmî duyuru varsa `UZATMA` başlığıyla link. Yoksa bir şey yazma.
   - `teyit` bekleyen profil veya `teyit: true` iş: `TEYİT` başlığıyla tek satır.
   - Ayın 20'sinden sonra: gelecek ayın `plan/<ay>` belgesi yoksa "`<Ay>` planı panelde yok — `/ay-plani <ay>` çalıştırın"; varsa ve `takvim` `false` ise `ay-plani` becerisinin 5. adımıyla etkinlikleri yaz.
   - Bugün gereken bir adım yapılamıyorsa (Gmail veya Google Takvim aracı oturumda yok, yazma reddedildi): `SORUN` başlığıyla kısa satır, ör. "Gmail bağlayıcısı bu oturumda yok — haftalık özet gönderilmedi." Diğer adımlara devam et.
5. **Panele kaydet:** `brifing/<bugün>` → `set {tarih, saat: <şimdiki saat, Europe/Istanbul>, metin, sayilar}`. Belge zaten varsa (aynı gün ikinci çalıştırma) önce oku, `ifVersion` ile `update` et.
6. **Pazartesi haftalık özet:** Kullanıcının **kendi** Gmail adresine gönder (yalnız ona; mükellefe asla). Konu: `Haftalık iş özeti — 7 Aralık 2026`. Gövde: brifing metni + "Geçen hafta tamamlanan: N iş" (`isler where durum == "yapildi"` ve `yapildi_tarih` ≥ bugün − 7) + panel linki. Adres bilinmiyorsa göndermek yerine taslak bırak ve söyle. Gmail aracı yoksa gönderme; 4. adımdaki `SORUN` satırı yeterli.
7. **Cevap:** Önce ilk satır, sonra bölümler. Telefonda okunacak; kısa tut, tablo kullanma.

## Örnek çıktı (uydurma kodlar)

```
3 Aralık 2026 Perşembe · 0 geciken · 0 bugün · 4 bu hafta

BU HAFTA
- 7 Ara Pzt · ORN1 · e-Defter beratı (Ağustos 2026) — iç hedef, son gün 14 Ara
- 7 Ara Pzt · ORN1 · Kasım 2026 evrakı: 3 kalem bekleniyor (Alış faturaları, Banka ekstreleri, Puantaj)

TEYİT
- ORN2 profili varsayımla kuruldu; panelde Ayarlar'dan teyit edin.
```
