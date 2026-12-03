"""Testler: python3 -m unittest discover -s tests   (çalışma klasörü: <eklenti>/motor)

Takvim motoru muhasebe-agent eklentisinden gelir; bulunamazsa tarih testleri atlanır.
Beklenen tarihler elle doğrulandı (hafta sonu ve resmî tatil kaymaları dahil).
"""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asistan import brifing as B  # noqa: E402
from asistan import olay as O  # noqa: E402
from asistan import plan as P  # noqa: E402
from asistan import tarih as T  # noqa: E402

try:
    T.takvim_modulu()
    MOTOR = True
except SystemExit:
    MOTOR = False

PROFIL = {
    "mukellefler": {
        "AAA": {"sermaye_sirketi": True,
                "yukumlulukler": ["berat", "muhtasar", "kdv", "sgk", "babs", "gecici", "kurumlar"],
                "evrak_gunu": 5, "evrak": ["alis", "banka"],
                "rutin": ["kapanis", "kdv_mutabakat"], "yil_sonu": ["stok", "degerleme"], "teyit": ""},
        "BBB": {"sermaye_sirketi": True, "yukumlulukler": ["muhtasar", "sgk"],
                "evrak_gunu": 3, "evrak": ["puantaj"], "rutin": ["kdv_mutabakat"], "teyit": "varsayım"},
    },
    "ozel_isler": [{"mukellef": "AAA", "kalem": "ozel-mahsup", "baslik": "Mahsup dilekçesi",
                    "son_gun": "2027-04-30", "ic_hedef_gun": 7}],
}


def bul(gorevler, kod, kalem):
    return next(g for g in gorevler if g["mukellef"] == kod and g["kalem"] == kalem)


@unittest.skipUnless(MOTOR, "muhasebe-agent takvim motoru bulunamadı")
class PlanTesti(unittest.TestCase):
    def test_aralik_2026(self):
        g, uyari = P.ay_plani("2026-12", PROFIL)
        self.assertEqual(uyari, [])
        m = bul(g, "AAA", "muhtasar")
        self.assertEqual((m["standart"], m["son_gun"], m["kaydi"]), ("2026-12-26", "2026-12-28", True))
        self.assertEqual(m["ic_hedef"], "2026-12-21")
        self.assertEqual(bul(g, "AAA", "kdv")["son_gun"], "2026-12-28")
        self.assertEqual(bul(g, "AAA", "sgk")["son_gun"], "2026-12-31")
        b = bul(g, "AAA", "berat")
        self.assertEqual((b["son_gun"], b["donem"], b["ic_hedef"]), ("2026-12-14", "2026/08", "2026-12-07"))
        # Evrak: 5 Aralık Cumartesi → 7 Aralık Pazartesi; dönem Kasım
        e = bul(g, "AAA", "evrak-alis")
        self.assertEqual((e["son_gun"], e["donem"]), ("2026-12-07", "2026/11"))
        # 191/391 mutabakatı KDV iç hedefine bağlı; KDV'si olmayan BBB'de yok
        self.assertEqual(bul(g, "AAA", "rutin-kdv_mutabakat")["son_gun"], "2026-12-21")
        self.assertFalse(any(x["mukellef"] == "BBB" and x["kalem"] == "rutin-kdv_mutabakat" for x in g))
        # Yıl sonu stok sayımı Aralık'ta, değerleme Ocak'ta
        self.assertEqual(bul(g, "AAA", "yilsonu-stok")["son_gun"], "2026-12-31")
        self.assertFalse(any(x["kalem"] == "yilsonu-degerleme" for x in g))
        # Profilde olmayan yükümlülük üretilmez; profil düzeyindeki teyit görevlere yazılmaz
        self.assertFalse(any(x["mukellef"] == "BBB" and x["kalem"] == "kdv" for x in g))
        self.assertFalse(any(x["teyit"] for x in g))
        self.assertEqual(bul(g, "BBB", "evrak-puantaj")["son_gun"], "2026-12-03")

    def test_ocak_2027_kayma_ve_degerleme(self):
        g, _ = P.ay_plani("2027-01", PROFIL)
        self.assertEqual(bul(g, "AAA", "muhtasar")["son_gun"], "2027-01-26")
        self.assertEqual(bul(g, "AAA", "kdv")["son_gun"], "2027-01-28")
        s = bul(g, "AAA", "sgk")  # 31 Ocak Pazar → 1 Şubat
        self.assertEqual((s["son_gun"], s["kaydi"]), ("2027-02-01", True))
        self.assertEqual(bul(g, "AAA", "yilsonu-degerleme")["son_gun"], "2027-01-11")  # 10 Ocak Pazar
        self.assertEqual(bul(g, "AAA", "rutin-kapanis")["son_gun"], "2027-01-11")

    def test_mayis_2027_kurban_bayrami(self):
        g, _ = P.ay_plani("2027-05", PROFIL)
        gv = bul(g, "AAA", "gecici")  # 17 Mayıs bayram → 20 Mayıs
        self.assertEqual((gv["standart"], gv["son_gun"], gv["kaydi"]), ("2027-05-17", "2027-05-20", True))
        self.assertIn("Kurban", gv["neden"])

    def test_nisan_2027_aralik_berati_ve_ozel_is(self):
        g, _ = P.ay_plani("2027-04", PROFIL)
        b = bul(g, "AAA", "berat")
        self.assertEqual(b["donem"], "2026/12")
        self.assertTrue(b["teyit"])
        self.assertIn("son ayı", b["not"])
        # Birleştirilen notlar arasında cümle sonu olmalı
        self.assertRegex(b["not"], r"[.!?;:] Hesap döneminin son ayı")
        self.assertEqual(bul(g, "AAA", "kurumlar")["son_gun"], "2027-04-30")
        o = bul(g, "AAA", "ozel-mahsup")  # iç hedef 23 Nisan tatil → 22 Nisan
        self.assertEqual((o["son_gun"], o["ic_hedef"]), ("2027-04-30", "2027-04-22"))

    def test_atla_ve_ops(self):
        g, _ = P.ay_plani("2026-12", PROFIL, atla={"2026-12_AAA_kdv"})
        self.assertFalse(any(P.gorev_id(x) == "2026-12_AAA_kdv" for x in g))
        gruplar = P.yazma_islemleri(g, "2026-12", "2026-12-03T05:00:00+00:00")
        ops = [o for grp in gruplar for o in grp]
        self.assertTrue(all(len(grp) <= 50 for grp in gruplar))
        self.assertEqual(ops[-1]["path"], "plan/2026-12")
        self.assertEqual(len(ops), len(g) + 1)
        # Sade belge: zorunlu alanlar kalır, varsayılanlar düşer
        evrak = next(o["data"] for o in ops if o["path"] == "isler/2026-12_AAA_evrak-alis")
        self.assertEqual(evrak["durum"], "bekliyor")
        self.assertNotIn("hatirlatma", evrak)
        self.assertNotIn("ic_hedef", evrak)
        kdv = next(o["data"] for o in ops if o["path"] == "isler/2026-12_BBB_muhtasar")
        self.assertTrue(kdv["kaydi"])


@unittest.skipUnless(MOTOR, "muhasebe-agent takvim motoru bulunamadı")
class TakvimOlayTesti(unittest.TestCase):
    def test_mevcut_etkinlik_tekrarlanmaz(self):
        g, _ = P.ay_plani("2026-12", PROFIL)
        mevcut = [{"date": "2026-12-28", "summary": "AAA Muhtasar (MPHB) + KDV Son Tarihi — Kasım 2026 Dönemi"}]
        ol = O.olaylar(g, P.sablon_yukle(), mevcut=mevcut, panel_url="https://ornek")
        son_gun = [o for o in ol if o["tur"] == "son_gun"]
        self.assertFalse(any(o["tarih"] == "2026-12-28" and o["summary"].startswith("AAA") for o in son_gun))
        bbb = next(o for o in son_gun if o["tarih"] == "2026-12-28" and o["summary"].startswith("BBB"))
        self.assertEqual(bbb["summary"], "BBB Muhtasar (MPHB) Son Tarihi — Kasım 2026 Dönemi")
        self.assertIn("Pazartesi'ye kaydı", bbb["description"])
        self.assertEqual(bbb["hatirlatma"], [3780, 900])
        ic = next(o for o in ol if o["tur"] == "ic_hedef" and o["tarih"] == "2026-12-21")
        self.assertEqual(ic["summary"], "İç hedef: AAA·BBB Muhtasar (MPHB) + KDV hazır — son gün 28 Ara")
        self.assertEqual(ic["renk"], "5")


class BrifingTesti(unittest.TestCase):
    ISLER = [
        {"id": "a", "mukellef": "AAA", "tur": "evrak", "kalem": "evrak-banka", "baslik": "Banka ekstreleri",
         "donem": "2026/11", "son_gun": "2026-12-01", "durum": "bekliyor"},
        {"id": "b", "mukellef": "AAA", "tur": "beyanname", "kalem": "berat", "baslik": "e-Defter beratı",
         "donem": "2026/08", "son_gun": "2026-12-14", "ic_hedef": "2026-12-07", "durum": "bekliyor", "sira": 10},
        {"id": "c", "mukellef": "AAA", "tur": "beyanname", "kalem": "kdv", "baslik": "KDV",
         "donem": "2026/11", "son_gun": "2026-12-28", "ic_hedef": "2026-12-21", "durum": "bekliyor"},
        {"id": "d", "mukellef": "BBB", "tur": "serbest", "kalem": "x", "baslik": "Bankayı ara",
         "son_gun": "2026-12-03", "durum": "bekliyor"},
        {"id": "e", "mukellef": "BBB", "tur": "beyanname", "kalem": "kdv", "baslik": "KDV",
         "son_gun": "2026-12-02", "durum": "yapildi"},
        {"id": "f", "mukellef": "AAA", "tur": "beyanname", "kalem": "muhtasar", "baslik": "Muhtasar",
         "donem": "2026/11", "son_gun": "2026-12-08", "ic_hedef": "2026-12-01", "durum": "bekliyor"},
    ]
    TAHSILAT = [
        {"mukellef": "AAA", "aciklama": "Kasım ücreti", "tutar": 12500, "vade": "2026-11-20", "durum": "acik"},
        {"mukellef": "BBB", "aciklama": "Çek", "tutar": 30000.5, "vade": "2026-12-08", "durum": "acik"},
        {"mukellef": "BBB", "aciklama": "Eski", "tutar": 999, "vade": "2026-10-01", "durum": "tahsil"},
    ]

    def test_siniflar(self):
        s = B.siniflandir(self.ISLER, date(2026, 12, 3))
        self.assertEqual([g["id"] for g in s["geciken"]], ["a"])
        self.assertEqual([g["id"] for g in s["bugun"]], ["d"])
        self.assertEqual([g["id"] for g in s["dikkat"]], ["f"])
        self.assertEqual([g["id"] for g in s["hafta"]], ["b"])  # iç hedef 7 Ara; KDV 21 Ara dışarıda

    def test_metin(self):
        m = B.metin(self.ISLER, self.TAHSILAT, date(2026, 12, 3))
        ilk = m.splitlines()[0]
        self.assertEqual(ilk, "3 Aralık 2026 Perşembe · 1 geciken · 1 bugün · 1 bu hafta")
        self.assertIn("AAA · Kasım 2026 evrakı: 1 kalem bekleniyor (Banka ekstreleri) — 1 Ara beklenendi, 2 gün geçti", m)
        self.assertIn("7 Ara Pzt · AAA · e-Defter beratı (Ağustos 2026) — iç hedef, son gün 14 Ara", m)
        self.assertIn("Vadesi geçen: 1 kalem · 12.500,00 TL", m)
        self.assertIn("7 gün içinde: 1 kalem · 30.000,50 TL", m)

    def test_tl(self):
        self.assertEqual(B.tl(1234567.891), "1.234.567,89 TL")
        self.assertEqual(B.tl(0), "0,00 TL")
        self.assertEqual(B.tl(-50), "-50,00 TL")

    def test_yaslandirma(self):
        t = B.tahsilat_ozet(self.TAHSILAT, date(2026, 12, 3))
        self.assertEqual(float(t["yaslandirma"]["0-30"]), 12500.0)
        self.assertEqual(len(t["acik"]), 2)

    def test_tahsilat_metni(self):
        m = B.tahsilat_metni(self.TAHSILAT, date(2026, 12, 3))
        self.assertTrue(m.startswith("Açık: 2 kalem · 42.500,50 TL"), m)
        self.assertIn("Yaşlandırma: 0-30 gün 12.500,00 TL", m)
        self.assertIn("- 20 Kas · AAA · Kasım ücreti — 12.500,00 TL, 13 gün geçti", m)
        self.assertIn("- 8 Ara · BBB · Çek — 30.000,50 TL", m)
        self.assertNotIn("Eski", m)


class YardimciTesti(unittest.TestCase):
    def test_ay_ve_donem(self):
        self.assertEqual(T.ay_ekle("2026-12", 1), "2027-01")
        self.assertEqual(T.ay_ekle("2027-01", -1), "2026-12")
        self.assertEqual(T.donem_adi("2026/11"), "Kasım 2026")
        self.assertEqual(O.donem_etiketi("2026"), "2026 Hesap Dönemi")

    def test_sablon_gecerli(self):
        s = P.sablon_yukle()
        self.assertEqual(len({v["sira"] for v in s["beyanname"].values()}), len(s["beyanname"]))
        ornek = json.loads((Path(P.SABLON).parent / "profil-ornegi.json").read_text(encoding="utf-8"))
        for m in ornek["mukellefler"].values():
            self.assertTrue(set(m["evrak"]) <= set(s["evrak"]))
            self.assertTrue(set(m["rutin"]) <= set(s["rutin"]))


if __name__ == "__main__":
    unittest.main()
