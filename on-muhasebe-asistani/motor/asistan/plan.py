"""Ay planı: bir takvim ayında yapılacak işleri mükellef profiline göre üretir.

Bir "ay planı", o ay içinde son günü veya hedef tarihi olan işlerdir:
  beyanname  → muhasebe-agent takvim motorunun satırları (profildeki yükümlülüklere süzülür)
  evrak      → önceki ayın belgeleri, profildeki "evrak_gunu"nde beklenir
  rutin      → aylık rutin (kapanış, ters bakiye, 191/391, tevkifat) ve yıl sonu işleri
  özel işler → profildeki tek seferlik, tarihli işler

Çıktı panelin `isler` koleksiyonuna yazılacak belgelerdir; kimlik `<ay>_<KOD>_<kalem>`.
"""
from __future__ import annotations

import calendar
import json
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from . import tarih as T

SABLON = Path(__file__).resolve().parents[2] / "veri" / "sablonlar.json"

ARALIK_BERAT_NOTU = (
    "Hesap döneminin son ayı: özel süre kuralı var (kaynaklar Nisan sonu ile izleyen ayın "
    "14'ü arasında çelişkili). Motorun verdiği erken tarih korundu; GİB'den teyit edin.")


def _birlestir(notlar: list[str]) -> str:
    """Notları cümle olarak birleştirir: son not dışındakiler noktalama ile biter."""
    parcalar = [n.strip() for n in notlar if n and n.strip()]
    return " ".join(n if i == len(parcalar) - 1 or n[-1] in ".!?;:" else n + "."
                    for i, n in enumerate(parcalar))


def sablon_yukle(yol: str | Path | None = None) -> dict:
    with open(yol or SABLON, encoding="utf-8") as f:
        return json.load(f)


def _slug(s: str) -> str:
    """Kimlikte kullanılacak güvenli parça; şablon anahtarları (a-z, 0-9, _) olduğu gibi kalır."""
    if re.fullmatch(r"[a-z0-9_]+", s):
        return s
    s = s.replace("ı", "i").replace("İ", "I")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40]


def gorev_id(g: dict) -> str:
    return f"{g['ay']}_{g['mukellef']}_{g['kalem']}"


def _gorev(ay: str, kod: str, kalem: str, tur: str, baslik: str, son: date, **ek) -> dict:
    g = {"ay": ay, "mukellef": kod, "tur": tur, "kalem": kalem, "baslik": baslik,
         "donem": "", "son_gun": son.isoformat(), "ic_hedef": None, "standart": None,
         "kaydi": False, "neden": "", "not": "", "teyit": False, "durum": "bekliyor",
         "yapildi_tarih": None, "hatirlatma": 0, "son_hatirlatma": None,
         "kaynak": "plan", "sira": 900}
    g.update(ek)
    return g


def _beyanname_kalemi(ad: str, sablon: dict) -> str | None:
    for kalem, b in sablon["beyanname"].items():
        if ad.startswith(b["onek"]):
            return kalem
    return None


def ay_plani(ay: str, profil: dict, sablon: dict | None = None,
             atla: set[str] | frozenset = frozenset()) -> tuple[list[dict], list[str]]:
    """(görevler, uyarılar) döndürür. `atla` içindeki kimlikler (panelde zaten var) üretilmez."""
    sablon = sablon or sablon_yukle()
    yil, a = map(int, ay.split("-"))
    tk = T.takvim_modulu()
    evrak_donemi = T.ay_ekle(ay, -1).replace("-", "/")
    gorevler: list[dict] = []
    uyari: list[str] = []

    for kod, m in profil["mukellefler"].items():
        # Profilin bütününe ait belirsizlik (ör. "ORN2 varsayımla kuruldu") görevlere yazılmaz;
        # panel ve brifing onu profilden okur. Görevdeki `teyit` yalnız o işe özgü belirsizliktir.
        yuk = set(m.get("yukumlulukler", []))
        kdv_ic_hedef: date | None = None

        satirlar = tk.ay_takvimi(yil, a, sermaye_sirketi=m.get("sermaye_sirketi", True),
                                 aylik_kdv="kdv" in yuk,
                                 iceride_hedef_gun=m.get("ic_hedef_gun", 7))
        for r in satirlar:
            kalem = _beyanname_kalemi(r["yukumluluk"], sablon)
            if kalem is None:
                kalem = "diger-" + _slug(r["yukumluluk"])
                b = {"baslik": r["yukumluluk"], "sira": 80}
                uyari.append(f"{kod}: takvim motorunda şablonda olmayan yükümlülük var: "
                             f"'{r['yukumluluk']}'. Plana eklendi; gerekmiyorsa 'gerek yok' işaretleyin.")
            elif kalem not in yuk:
                continue
            else:
                b = sablon["beyanname"][kalem]
            ic = T.geri_kaydir(date.fromisoformat(r["ic_hedef"]))
            notlar = [r.get("not", "")]
            teyit = False
            if kalem == "berat" and r["donem"].endswith("/12"):
                notlar.append(ARALIK_BERAT_NOTU)
                teyit = True
            g = _gorev(ay, kod, kalem, "beyanname", b["baslik"], date.fromisoformat(r["son_gun"]),
                       resmi_ad=r["yukumluluk"], donem=r["donem"], standart=r["standart"],
                       kaydi=r["kaydi"], neden=r["neden"], ic_hedef=ic.isoformat(),
                       teyit=teyit, sira=b["sira"])
            g["not"] = _birlestir(notlar)
            gorevler.append(g)
            if kalem == "kdv":
                kdv_ic_hedef = ic

        if m.get("evrak"):
            gun = min(int(m.get("evrak_gunu", 5)), 28)
            beklenen = T.ileri_kaydir(date(yil, a, gun))
            for i, e in enumerate(m["evrak"]):
                if e not in sablon["evrak"]:
                    uyari.append(f"{kod}: bilinmeyen evrak türü '{e}' (şablonda yok); başlık olarak kullanıldı.")
                gorevler.append(_gorev(ay, kod, "evrak-" + _slug(e), "evrak",
                                       sablon["evrak"].get(e, e), beklenen,
                                       donem=evrak_donemi, sira=100 + i))

        for i, r in enumerate(m.get("rutin", [])):
            s = sablon["rutin"].get(r)
            if s is None:
                uyari.append(f"{kod}: bilinmeyen rutin '{r}' atlandı.")
                continue
            if s.get("kdv_ic_hedef"):
                if kdv_ic_hedef is None:
                    continue  # KDV yükümlülüğü yoksa 191/391 ve tevkifat listesi de yok
                son = kdv_ic_hedef
            else:
                son = T.ileri_kaydir(date(yil, a, s["gun"]))
            gorevler.append(_gorev(ay, kod, "rutin-" + _slug(r), "rutin", s["baslik"], son,
                                   donem=evrak_donemi, sira=200 + i))

        for i, r in enumerate(m.get("yil_sonu", [])):
            s = sablon["yil_sonu"].get(r)
            if s is None:
                uyari.append(f"{kod}: bilinmeyen yıl sonu işi '{r}' atlandı.")
                continue
            if s["ay"] != a:
                continue
            gun = date(yil, a, min(s["gun"], calendar.monthrange(yil, a)[1]))
            # Aralık işleri yıl içinde bitmeli (geri kaydır); Ocak işleri ileri kayar.
            son = T.geri_kaydir(gun) if a == 12 else T.ileri_kaydir(gun)
            gorevler.append(_gorev(ay, kod, "yilsonu-" + _slug(r), "rutin", s["baslik"], son,
                                   donem=str(yil if a == 12 else yil - 1), sira=300 + i))

    for o in profil.get("ozel_isler", []):
        if o["son_gun"][:7] != ay:
            continue
        son = date.fromisoformat(o["son_gun"])
        fark = int(o.get("ic_hedef_gun", 7))
        ic = T.geri_kaydir(son - timedelta(days=fark)).isoformat() if fark else None
        g = _gorev(ay, o["mukellef"], o.get("kalem") or "ozel-" + _slug(o["baslik"]),
                   o.get("tur", "rutin"), o["baslik"], son, ic_hedef=ic,
                   donem=o.get("donem", ""), sira=400)
        g["not"] = o.get("not", "")
        gorevler.append(g)

    gorevler = [g for g in gorevler if gorev_id(g) not in atla]
    gorevler.sort(key=lambda g: (g["son_gun"], g["mukellef"], g["sira"]))
    return gorevler, uyari


ZORUNLU = ("ay", "mukellef", "tur", "kalem", "baslik", "son_gun", "durum", "kaynak", "sira")


def sade(g: dict) -> dict:
    """Varsayılan değerli alanları atar (boş not, sıfır hatırlatma, False, None).
    Panel ve brifing eksik alanı varsayılan sayar; belge küçük kalır."""
    return {k: v for k, v in g.items() if k in ZORUNLU or v not in (None, False, "", 0)}


def yazma_islemleri(gorevler: list[dict], ay: str, olusturma: str, takvim: bool = False) -> list[list[dict]]:
    """db_write için 50'lik işlem grupları: görevler + plan/<ay> kaydı."""
    ops = [{"op": "set", "path": "isler/" + gorev_id(g), "data": sade(g)} for g in gorevler]
    ops.append({"op": "merge", "path": "plan/" + ay,
                "data": {"ay": ay, "eklenen": len(gorevler), "olusturma": olusturma, "takvim": takvim}})
    return [ops[i:i + 50] for i in range(0, len(ops), 50)]
