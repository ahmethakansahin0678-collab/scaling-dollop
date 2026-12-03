---
name: is-takibi
description: İş Takip Paneli veritabanında işleri okur ve günceller — beyanname verildi, evrak geldi, yeni iş ekle, ertele, "gerek yok", ne kaldı, gecikenler. Panelin veri şeması ve güvenli yazma kuralları burada. 'KDV verildi', 'evrak geldi', 'şu işi ekle', 'ne kaldı', 'gecikenler', 'bunu yapmayacağız' isteklerinde kullan.
---
# İş takibi (panel veritabanı)

## Paneli bul

`list_artifacts` → `query: "İş Takip Paneli"` → `slug`. Slug'ı hiçbir dosyaya yazma. Bugünün tarihi her zaman **Europe/Istanbul** saatine göre alınır.

## Koleksiyonlar

### `isler/<kimlik>` — işler

Motorun ürettiği işlerde kimlik `<ay>_<KOD>_<kalem>` biçimindedir (ör. `2026-12_ORN1_kdv`). Panelden eklenen işlerin kimliği otomatiktir; kimliğe değil alanlara göre ara.

| Alan | Anlam |
|---|---|
| `ay` | Takip ayı (`2026-12`). Son günün ayı olmayabilir: 31 Ocak'tan 1 Şubat'a kayan Aralık dönemi SGK'sı `2027-01` ayında durur. |
| `mukellef` | Kısa kod veya `GENEL` |
| `tur` | `beyanname`, `evrak`, `rutin`, `serbest` |
| `kalem` | `berat`, `muhtasar`, `kdv`, `sgk`, `babs`, `gecici`, `kurumlar`, `gelir`; `evrak-alis` …; `rutin-kapanis` …; `yilsonu-stok` …; `ozel-…`; `serbest` |
| `baslik`, `resmi_ad` | Kısa ve resmî ad |
| `donem` | `2026/11`, `2026`, `2027 1. dönem (Ocak–Mart)` |
| `son_gun` | Tatil kayması uygulanmış son gün (`YYYY-AA-GG`) |
| `ic_hedef` | Beyannamelerde son gün − 7, iş gününe geri kaydırılmış |
| `standart`, `kaydi`, `neden` | Kaymadan önceki tarih, kaydı mı, neden (hafta sonu / bayram adı) |
| `not`, `teyit` | Açıklama; `teyit: true` ise tarih veya kural doğrulanmalı |
| `durum` | `bekliyor`, `yapildi`, `gerek_yok` |
| `yapildi_tarih` | İşaretlendiği gün |
| `hatirlatma`, `son_hatirlatma` | Evrak için mükellefe **gönderilmiş** hatırlatma sayısı ve son tarihi |
| `son_taslak` | Asistanın hazırladığı son Gmail taslağının tarihi |
| `kaynak` | `plan` (motor), `panel` (elle), `asistan` |
| `sira` | Sıralama (beyanname 10–75, evrak 100+, rutin 200+, yıl sonu 300+, özel 400, serbest 500) |

Varsayılan değerli alanlar (boş not, `false`, `0`) belgede bulunmayabilir; yoksa varsayılanı kabul et.

### `ayarlar/genel`

`mukellefler.<KOD>`: `sermaye_sirketi`, `yukumlulukler[]`, `evrak_gunu`, `evrak[]`, `rutin[]`, `yil_sonu[]`, `eposta`, `teyit`. Ayrıca `ozel_isler[]`, `imza`, `tatiller[]` (panelin iş günü hesabı için tam gün tatiller), `sabah_brifingi`, `surum`. Bu belge aynı zamanda plan motorunun profilidir (`ay-plani`).

### Diğerleri

| Belge | Alanlar |
|---|---|
| `plan/<ay>` | `ay`, `eklenen`, `olusturma`, `takvim` (etkinlikler yazıldı mı), `takvim_olay`, `takvim_tarih` |
| `brifing/<YYYY-AA-GG>` | `tarih`, `saat`, `metin`, `sayilar` — panel en yenisini gösterir |
| `gunluk/<YYYY-AA-GG>_<KOD>` | `tarih`, `mukellef`, `isaretli` (`a1`…`a6` akış, `k1`…`k8` gün sonu kontrolü), `tamam`, `toplam` |
| `tahsilat/<kimlik>` | `tahsilat-takibi` becerisine bak |

## Yazma kuralları

- Var olan belgeye yazmadan hemen önce oku; `update` işlemine okuduğun `ifVersion`'ı ver. Çakışmada yeniden oku: kullanıcı panelde değiştirmiş olabilir, onun değişikliğini ezme.
- Tek `db_write` en çok 50 işlem; büyük çağrılardan sonra 2 saniye bekle. Yeniden denenebilecek çağrılara `idempotencyKey` ver.
- Motorun ürettiği işi **silme**; gerekmiyorsa `durum: "gerek_yok"` yap ve `not`a nedenini yaz. Silinen iş, plan yeniden üretilirse geri gelir.
- Yasal son günü (`beyanname`) kendiliğinden erteleme. Yalnız resmî süre uzatmasında, kullanıcı onayıyla `son_gun`ı değiştir ve `not`a duyuru linkini ekle; `ay` alanını değiştirme.

## Sık istekler

**"KDV verildi" / "ORN1 muhtasar tamam"** — `isler` içinde `mukellef`, `kalem` ve `durum == "bekliyor"` ile ara; birden çok dönem açıksa en erken `son_gun`lı olanı seç, kullanıcı dönem söylediyse onu. Hâlâ belirsizse sor. Sonra `update {durum: "yapildi", yapildi_tarih: <bugün>}`. Cevap tek satır: `ORN1 · KDV (Kasım 2026) yapıldı olarak işaretlendi — sıradaki: SGK prim, son gün 31 Aralık.`

**"ORN2 evrakı geldi" / "banka ekstreleri geldi"** — ilgili dönemin `tur == "evrak"` işlerini bul; yalnız söylenen kalemleri işaretle. "Hepsi" denirse hepsini.

**Yeni iş** — kimlik `isler/<ay>_<KOD>_serbest-<kısa-ad>` (varsa sonuna `-2`). Alanlar: `ay` = `son_gun`un ayı, `tur: "serbest"`, `kalem: "serbest"`, `baslik`, `son_gun`, `durum: "bekliyor"`, `kaynak: "asistan"`, `sira: 500`, gerekiyorsa `not`.

**Ertele / tarih değiştir** — `update {son_gun: …}`. `kaynak` `plan` değilse `ay`ı da yeni tarihin ayına çek (panel de böyle yapar).

**"Ne kaldı" / "gecikenler"** — `db_query isler where durum == "bekliyor"`, gerekirse `mukellef` veya `ay` filtresiyle. Sınıflama ve sıralama için `sabah-brifingi` becerisindeki motor komutunu kullan; tarih karşılaştırmasını zihinden yapma.
