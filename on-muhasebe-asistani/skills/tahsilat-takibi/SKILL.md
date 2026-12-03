---
name: tahsilat-takibi
description: Müşavirlik ücreti, çek, senet ve diğer alacakların vadesini panelin tahsilat listesinde izler; vadesi geçenleri yaşlandırır (0-30, 31-60, 61-90, 90+ gün), yeni kalem ekler, tahsil edildi işaretler, nazik ödeme hatırlatması taslağı hazırlar. 'Tahsilat listesi', 'vadesi geçen', 'şu çeki ekle', 'ücret hatırlatması', 'tahsil edildi' isteklerinde kullan.
---
# Tahsilat takibi

Bu liste ofisin kendi alacakları ve çek-senet portföyüdür. Bir şirketin 120/320 cari hesaplarının yaşlandırması muhasebe-agent'ın `yaslandirma` becerisidir.

## Şema: `tahsilat/<kimlik>`

| Alan | Anlam |
|---|---|
| `mukellef` | Kısa kod veya cari adı |
| `tur` | `ucret` (müşavirlik ücreti), `cek`, `senet`, `alacak` |
| `tutar` | TL, sayı |
| `vade` | `YYYY-AA-GG` |
| `aciklama`, `not` | Metin |
| `durum` | `acik`, `tahsil` |
| `tahsil_tarihi`, `olusturma` | Tarihler |

## İşlemler

- **Özet:** `db_query tahsilat where durum == "acik"` → satırları `tahsilat.jsonl` dosyasına (geçici klasör). Toplam, yaşlandırma ve kalem listesi motordan:
  ```bash
  cd <eklenti>/motor
  python3 -m asistan tahsilat --bugun 2026-12-03 --tahsilat tahsilat.jsonl
  ```
  Çıktıdaki tutarları aynen kullan (`12.500,00 TL` biçimi); toplamı zihinden yapma.
- **Ekle:** kimlik `tahsilat/<vade>_<KOD>_<tur>_<kısa-ad>`; alanlar yukarıdaki gibi, `durum: "acik"`, `olusturma`: şimdiki zaman (ISO).
- **Tahsil edildi:** `update {durum: "tahsil", tahsil_tarihi: <bugün>}` (`ifVersion` ile). Kısmi tahsilatta kalan tutarla `tutar`ı güncelle ve `not`a tahsil edilen kısmı yaz.
- **Hatırlatma:** Vadesi geçen ücret için `veri/eposta-sablonlari.md` içindeki ödeme hatırlatması metniyle Gmail **taslağı** (alıcı: profildeki `eposta`). Asla gönderme. Çek ve senette hatırlatma yerine kullanıcıya bankaya ibraz / protesto tarihini hatırlat.
