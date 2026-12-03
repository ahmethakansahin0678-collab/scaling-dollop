---
name: ay-plani
description: Bir ayın işlerini (beyanname ve ödeme son günleri, mükelleften beklenen evrak, rutin kontroller, yıl sonu ve özel işler) mükellef profillerinden ve takvim motorundan üretip İş Takip Paneli'ne ekler; eksik Google Takvim etkinliklerini (son gün ve iç hedef, 3 gün ve 1 gün önce hatırlatma) yazar. 'Ocak planını çıkar', 'gelecek ayı hazırla', 'takvime ekle', 'yeni mükellef ekledim, planı güncelle' isteklerinde kullan.
---
# Ay planı

Plan **eklemelidir**: panelde zaten olan işe dokunmaz, kullanıcının işaretleri ve notları korunur. Aynı ay için tekrar çalıştırmak güvenlidir.

## 1. Profil

`db_get ayarlar/genel` → `data`yı çalışma klasöründe `profil.json` olarak kaydet (depoya değil). Bu belge plan motorunun profilidir: `mukellefler`, `ozel_isler`, `imza`. Yapı örneği: `<eklenti>/veri/profil-ornegi.json`.

## 2. Paneldeki işler

`db_query isler where ay == "<ay>"` → kimlikleri virgülle birleştir (`--atla`). Sorgu satırlarını `isler-<ay>.jsonl` olarak da sakla (5. adım).

## 3. Üret

```bash
cd <eklenti>/motor
python3 -m asistan plan --ay 2027-06 --profil profil.json --atla "<kimlikler>" --ops > ops.json
```

- Çıktı işlem gruplarının listesidir; her grup en çok 50 işlem, bir `db_write` çağrısı. Son grup `plan/<ay>` için `merge` içerir.
- `UYARI:` satırlarını (stderr) kullanıcıya aktar: şablonda olmayan yükümlülük, profil eksikliği gibi.
- "takvim motoru bulunamadı" hatası: muhasebe-agent eklentisi yüklü değil ya da yol farklı. `MUHASEBE_AGENT_MOTOR=<muhasebe-agent>/motor` ile göster. Tarih uydurma.
- Dini bayram tarihleri muhasebe-agent'ın `veri/tatiller.csv` dosyasından gelir ve "doğrula" etiketlidir. Yeni bir yılın ilk planından önce resmî takvimle karşılaştır; panelin iş günü hesabı için `python3 -m asistan tatiller --yil <yıl>` çıktısını `ayarlar/genel.tatiller` alanına ekle (`ifVersion` ile `update`).

## 4. Panele yaz

Her grubu sırayla `db_write` ile gönder, aralarında 2 saniye bekle. Yeni belgelerde `ifVersion` gerekmez. `plan/<ay>` zaten varsa o işleme okuduğun `ifVersion`ı ekle. Sonra `db_query isler where ay == "<ay>"` ile sayıyı doğrula.

## 5. Takvim (Google Calendar bağlıysa)

1. Ayın beyanname işlerinin en erken `ic_hedef` ile en geç `son_gun`u arasındaki etkinlikleri `list_events` ile oku; `[{"summary", "date"}]` olarak `mevcut.json`a yaz (`date` = etkinliğin `start.date`'i).
2. Etkinlik tanımlarını üret (panel linki `get_artifact` sonucundaki `url`):
   ```bash
   python3 -m asistan takvim --isler isler-<ay>.jsonl --ay 2027-06 --mevcut mevcut.json --panel-url <panel-url>
   ```
   Motor takvimde zaten olan son gün etkinliğini (aynı gün, aynı kod, aynı yükümlülük) atlar; muhasebe-agent'ın yazdıklarını tekrar etmez.
3. Her tanım için `create_event`: `summary`, `description`, `allDay: true`, `startTime: <tarih>T00:00:00`, `endTime: <ertesi gün>T00:00:00`, `overrideReminders`: `hatirlatma` listesindeki her dakika için `{"method": "popup", "minutes": …}`, `renk` doluysa `colorId`, `availability: "AVAILABILITY_FREE"`.
   - 3780 dakika = 3 gün önce 09:00, 900 dakika = 1 gün önce 09:00 (tüm gün etkinliklerinde süre gece yarısından sayılır).
   - İç hedef etkinlikleri sarı (`colorId: "5"`), mükellefleri tek etkinlikte birleştirir.
4. Takvimdeki var olan etkinlikleri **değiştirme ve silme**; kullanıcının ya da muhasebe-agent'ın olabilir.
5. `plan/<ay>` → `update {takvim: true, takvim_olay: <sayı>, takvim_tarih: <bugün>}` (`ifVersion` ile).

Takvim açıklamalarına tutar, e-posta adresi veya kişisel veri yazma; yalnız kod, yükümlülük, dönem ve tarih.

## 6. Rapor

Tek paragraf: kaç iş eklendi (mükellef başına), kaç etkinlik yazıldı, kayan son günler (neden ile), teyit bekleyenler. Örnek: `Haziran 2027: 31 iş eklendi (ORN1 17, ORN2 14); takvime 9 etkinlik yazıldı. KDV 28 Haziran Pazartesi (standart). Teyit: ORN2 profili.`
