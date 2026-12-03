# Ön Muhasebe Asistanı

Mali müşavirlik ofisinin günlük işlerini takip eden Claude eklentisi. **muhasebe-agent**'ın kardeşidir: o hesabı yapar, bu işin peşini bırakmaz. Hangi beyannamenin ne zaman verileceğini, hangi mükelleften hangi evrakın beklendiğini, günlük kontrolleri ve tahsilatları tek bir web panelinde tutar; her sabah ne yapılacağını söyler.

## Ne yapar

| İş | Nasıl |
|---|---|
| Beyanname ve ödeme takvimi | Son günler muhasebe-agent takvim motorundan gelir: hafta sonu ve bayram kayması, son günden 7 gün önceki iç hedef dahil. Muhtasar-prim hizmet, KDV, SGK, Ba-Bs, e-defter beratı, geçici vergi, kurumlar/gelir vergisi. |
| Mükelleften evrak takibi | Her ay mükellefin evrak gününde (varsayılan ayın 5'i, iş gününe kaydırılır) beklenen belgeler listelenir. Geciken evrak için kademeli, kibar hatırlatma e-postası **taslağı** hazırlanır. |
| Günlük ön muhasebe kontrolü | Mükellef başına T+1 akış (6 adım) ve gün sonu kontrolü (8 madde); ayrıca aylık kapanış, ters bakiye, 191/391 mutabakatı, yıl sonu sayımları. |
| Tahsilat ve vade | Müşavirlik ücreti, çek, senet ve diğer alacaklar; vadesi geçenlerin yaşlandırması. |

**Hatırlatmalar**

- **Sabah brifingi:** Hafta içi her sabah zamanlanmış görev paneli okur, brifingi panele yazar ve telefona bildirim gönderir.
- **Google Takvim:** Her son gün için tüm gün etkinliği (3 gün ve 1 gün önce 09:00'da hatırlatma) ve mükellefleri birleştiren sarı iç hedef etkinliği (1 gün önce). Takvimde zaten olan etkinlik tekrar yazılmaz.
- **E-posta özeti:** Pazartesi sabahı haftanın özeti yalnız sizin adresinize.
- **Mükellefe e-posta:** Yalnız Gmail taslağı. Gönderen her zaman sizsiniz.

## Panel

"İş Takip Paneli" adlı özel Claude artifact'ı. Bölümler: **Gündem** (geciken, bugün, bu hafta, sabah brifingi), **Günlük kontrol**, **Ay sayfası** (mükellef × yükümlülük tablosu), **Tahsilat**, **Ayarlar** (mükellef profilleri, e-posta adresleri, imza). Paneldeki her işaret asistanın gördüğü veridir: "KDV verildi mi?" sorusunu panelden cevaplar.

## Parçalar

| Yol | İçerik |
|---|---|
| `agents/on-muhasebe-asistani.md` | Asistanın görev tanımı ve değişmez kuralları |
| `skills/` | `sabah-brifingi`, `is-takibi` (panel şeması), `ay-plani`, `evrak-takibi`, `tahsilat-takibi` |
| `commands/` | `/bugun`, `/is`, `/evrak`, `/ay-plani` |
| `motor/asistan/` | Python motoru: plan, brifing, takvim etkinlikleri, tahsilat özeti (yalnız standart kütüphane) |
| `motor/tests/` | Birim testleri |
| `panel/index.html` | Web takip paneli (tek dosya; artifact veritabanını kullanır) |
| `veri/sablonlar.json` | Beyanname, evrak, rutin ve yıl sonu şablonları |
| `veri/eposta-sablonlari.md` | Evrak ve ödeme hatırlatma metinleri, haftalık özet biçimi |
| `veri/profil-ornegi.json` | Uydurma örnek mükellef profili |

## Kurulum

1. **muhasebe-agent** eklentisi kurulu olmalı: takvim motoru oradan çağrılır, kopyalanmaz. Motor başka bir yerdeyse yolunu verin: `MUHASEBE_AGENT_MOTOR=/yol/muhasebe-agent/motor`.
2. Bu klasörü muhasebe-agent'ı yüklediğiniz yolla Claude'a eklenti olarak ekleyin. Yerelde denemek için:
   ```bash
   claude --plugin-dir on-muhasebe-asistani
   ```
3. Panel zaten yayımlıysa başka bir şey gerekmez; asistan onu adıyla bulur. Sıfırdan kurmak için `panel/index.html` dosyasını Claude'a artifact olarak yayımlatın, veritabanı ve kullanıcı yeteneklerini bildirin, `ayarlar/genel` belgesine profilleri yazın (yapı: `veri/profil-ornegi.json`) ve `/ay-plani` çalıştırın.

Python 3.10 veya üstü; ek paket gerekmez.

## Kullanım

```text
/bugun                      bugünün brifingi
/is ORN1 KDV verildi        işi yapıldı işaretle
/is 15 Ocak ORN2 kira sözleşmesini yenile
/evrak                      geciken evrak ve hatırlatma taslakları
/ay-plani 2027-06           ayın işlerini panele ve takvime ekle
```

Doğal dille de olur: "bu hafta neler yetişmeli?", "ORN2'nin banka ekstreleri geldi", "vadesi geçen tahsilatlar".

## Motor

```bash
cd motor
python3 -m asistan plan --ay 2027-06 --profil profil.json --ops
python3 -m asistan brifing --bugun 2026-12-03 --isler isler.jsonl --tahsilat tahsilat.jsonl
python3 -m asistan takvim --isler isler.jsonl --ay 2027-06 --mevcut mevcut.json --panel-url <panel-adresi>
python3 -m asistan tahsilat --bugun 2026-12-03 --tahsilat tahsilat.jsonl
python3 -m asistan tatiller --yil 2027
```

Girdi dosyaları JSON dizi veya satır başına bir JSON (panel sorgusu çıktısı) olabilir. Testler:

```bash
cd motor && python3 -m unittest discover -s tests
```

## Gizlilik

- Bu depo herkese açıktır. Mükellef profilleri, e-posta adresleri, tutarlar ve panelin adresi **depoya yazılmaz**; gerçek veri yalnız panelin özel veritabanındadır ve siz paylaşmadıkça yalnız siz görürsünüz. Depodaki örnekler uydurma kodlar kullanır (ORN1, ORN2).
- Mükellefe hiçbir e-posta otomatik gönderilmez.
- Asistan beyanname göndermez, e-defter beratı yüklemez, muhasebe programına kayıt atmaz.

## Bilinen sınırlar

- Dini bayram tarihleri muhasebe-agent'ın tatil listesinden gelir ve "doğrula" etiketlidir; yeni yılın ilk planından önce resmî takvimle karşılaştırın.
- Hesap döneminin son ayına (Aralık) ait e-defter beratında motor genel kuralı (izleyen 4. ayın 14'ü) uygular. Bu ay için özel süre kuralı kaynaklarda çelişkili olduğundan iş "teyit" etiketiyle gelir; GİB'den doğrulayın.
- KDV2 (sorumlu sıfatıyla KDV) beyannamesi şablonda yoktur; gerekiyorsa panelden iş olarak ekleyin.
- GİB veya SGK süre uzatması otomatik uygulanmaz: asistan duyuruyu bulur, linkiyle bildirir, son günü sizin onayınızla değiştirir.
- Zamanlanmış sabah görevi bu eklentiye değil panele dayanır. Eklenti o oturumda yüklü değilse görev yeni ayın planını kendisi üretemez; brifingde "`/ay-plani` çalıştırın" diye hatırlatır.
- Görevin pazartesi e-postası, evrak taslakları ve yeni ayın takvim etkinlikleri için Gmail ve Google Takvim bağlayıcıları görevde seçili olmalıdır. Değilse brifing yine panele yazılır; yapılamayan adım brifingin sonunda `SORUN` başlığıyla bildirilir.
