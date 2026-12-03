"""Sabah brifingi: açık işleri bugüne göre sınıflar ve kısa bir metin üretir.

Sınıflar (yalnız durumu "bekliyor" olan işler):
  geciken  son günü geçmiş
  bugun    son günü veya iç hedefi bugün
  dikkat   iç hedefi geçmiş, son günü gelmemiş
  hafta    son günü ya da iç hedefi önümüzdeki 7 gün içinde
Panel (panel/index.html) aynı kuralları JavaScript ile uygular.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from . import tarih as T

TUR_ADI = {"beyanname": "Beyanname", "evrak": "Evrak", "rutin": "Rutin", "serbest": "İş"}


def tl(x) -> str:
    """12500 → '12.500,00 TL'"""
    q = Decimal(str(x or 0)).quantize(Decimal("0.01"))
    isaret = "-" if q < 0 else ""
    tam, kesir = f"{abs(q):.2f}".split(".")
    gruplu = ""
    while len(tam) > 3:
        gruplu = "." + tam[-3:] + gruplu
        tam = tam[:-3]
    return f"{isaret}{tam}{gruplu},{kesir} TL"


def siniflandir(isler: list[dict], bugun: date, ufuk_gun: int = 7) -> dict[str, list[dict]]:
    b = bugun.isoformat()
    ufuk = (bugun + timedelta(days=ufuk_gun)).isoformat()
    s: dict[str, list[dict]] = {"geciken": [], "bugun": [], "dikkat": [], "hafta": []}
    for g in isler:
        if g.get("durum", "bekliyor") != "bekliyor":
            continue
        son, ic = g["son_gun"], g.get("ic_hedef")
        if son < b:
            s["geciken"].append(g)
        elif son == b or ic == b:
            s["bugun"].append(g)
        elif ic and ic < b:
            s["dikkat"].append(g)
        elif (ic or son) <= ufuk:
            s["hafta"].append(g)
    anahtar = {
        "geciken": lambda g: (g["son_gun"], g["mukellef"], g.get("sira", 900)),
        "bugun": lambda g: (g["mukellef"], g.get("sira", 900)),
        "dikkat": lambda g: (g["son_gun"], g["mukellef"], g.get("sira", 900)),
        "hafta": lambda g: (g.get("ic_hedef") or g["son_gun"], g["mukellef"], g.get("sira", 900)),
    }
    for k in s:
        s[k].sort(key=anahtar[k])
    return s


def tahsilat_ozet(tahsilat: list[dict], bugun: date, ufuk_gun: int = 7) -> dict:
    b = bugun.isoformat()
    ufuk = (bugun + timedelta(days=ufuk_gun)).isoformat()
    acik = [t for t in tahsilat if t.get("durum", "acik") == "acik"]
    geciken = sorted((t for t in acik if t["vade"] < b), key=lambda t: t["vade"])
    yaklasan = sorted((t for t in acik if b <= t["vade"] <= ufuk), key=lambda t: t["vade"])
    yas = {"0-30": Decimal(0), "31-60": Decimal(0), "61-90": Decimal(0), "90+": Decimal(0)}
    for t in geciken:
        gun = (bugun - date.fromisoformat(t["vade"])).days
        dilim = "0-30" if gun <= 30 else "31-60" if gun <= 60 else "61-90" if gun <= 90 else "90+"
        yas[dilim] += Decimal(str(t.get("tutar") or 0))

    def toplam(lst):
        return sum((Decimal(str(t.get("tutar") or 0)) for t in lst), Decimal(0))
    return {"acik": acik, "geciken": geciken, "yaklasan": yaklasan,
            "acik_toplam": toplam(acik), "geciken_toplam": toplam(geciken),
            "yaklasan_toplam": toplam(yaklasan), "yaslandirma": yas}


def tahsilat_metni(tahsilat: list[dict], bugun: date, ufuk_gun: int = 7) -> str:
    """Açık tahsilatların düz metin özeti: toplamlar, yaşlandırma, kalem kalem vadesi geçen ve yaklaşan."""
    o = tahsilat_ozet(tahsilat, bugun, ufuk_gun)

    def kalem(t, ek=""):
        vade = date.fromisoformat(t["vade"])
        on = " · ".join(x for x in (T.kisa(vade), t.get("mukellef", ""), t.get("aciklama", "")) if x)
        return f"- {on} — {tl(t.get('tutar'))}{ek}"

    satir = [f"Açık: {len(o['acik'])} kalem · {tl(o['acik_toplam'])}"]
    if o["geciken"]:
        satir.append(f"Vadesi geçen: {len(o['geciken'])} kalem · {tl(o['geciken_toplam'])}")
        satir.append("Yaşlandırma: " + " · ".join(f"{k} gün {tl(v)}" for k, v in o["yaslandirma"].items() if v))
        satir += [kalem(t, f", {(bugun - date.fromisoformat(t['vade'])).days} gün geçti") for t in o["geciken"]]
    if o["yaklasan"]:
        satir.append(f"{ufuk_gun} gün içinde: {len(o['yaklasan'])} kalem · {tl(o['yaklasan_toplam'])}")
        satir += [kalem(t) for t in o["yaklasan"]]
    return "\n".join(satir)


def _evrak_satirlari(gs: list[dict], bugun: date, sinif: str) -> list[tuple[tuple, str]]:
    """Aynı mükellefin aynı gün beklenen evrakını tek satırda toplar: [(sıralama, satır)]."""
    grup: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for g in gs:
        grup[(g["son_gun"], g["mukellef"], g.get("donem", ""))].append(g)
    out = []
    for (son, kod, donem), lst in sorted(grup.items()):
        son_t = date.fromisoformat(son)
        # Kısa ad: parantez ve virgülden önceki kısım ("Puantaj, personel …" → "Puantaj")
        adlar = ", ".join(x["baslik"].split(" (")[0].split(",")[0] for x in lst)
        govde = f"{kod} · {T.donem_adi(donem)} evrakı: {len(lst)} kalem bekleniyor ({adlar})"
        if sinif == "geciken":
            satir = f"{govde} — {T.kisa(son_t)} beklenendi, {(bugun - son_t).days} gün geçti"
        elif sinif == "hafta":
            satir = f"{T.kisa(son_t)} {T.GUN_KISA[son_t.weekday()]} · {govde}"
        else:
            satir = govde
        out.append(((son, kod, 100), satir))
    return out


def _satir(g: dict, bugun: date, sinif: str) -> tuple[tuple, str]:
    son = date.fromisoformat(g["son_gun"])
    ic = date.fromisoformat(g["ic_hedef"]) if g.get("ic_hedef") else None
    ad = g["baslik"] + (f" ({T.donem_adi(g['donem'])})" if g.get("donem") and g["tur"] == "beyanname" else "")
    on = f"{g['mukellef']} · {ad}"
    sira = (g["son_gun"], g["mukellef"], g.get("sira", 900))
    if sinif == "geciken":
        return sira, f"{on} — son gün {T.kisa(son)}, {(bugun - son).days} gün geçti"
    if sinif == "bugun":
        if son == bugun:
            return sira, f"{on} — SON GÜN bugün"
        return sira, f"{on} — iç hedef bugün, son gün {T.kisa(son)}"
    if sinif == "dikkat":
        return sira, f"{on} — iç hedef {T.kisa(ic)} geçti, son gün {T.kisa(son)} ({(son - bugun).days} gün kaldı)"
    if ic and bugun <= ic < son:
        return ((g["ic_hedef"], g["mukellef"], g.get("sira", 900)),
                f"{T.kisa(ic)} {T.GUN_KISA[ic.weekday()]} · {on} — iç hedef, son gün {T.kisa(son)}")
    return sira, f"{T.kisa(son)} {T.GUN_KISA[son.weekday()]} · {on} — son gün"


def metin(isler: list[dict], tahsilat: list[dict], bugun: date, ufuk_gun: int = 7) -> str:
    """Bildirime ve e-postaya giden düz metin. İlk satır tek başına okunabilir özet."""
    s = siniflandir(isler, bugun, ufuk_gun)
    t = tahsilat_ozet(tahsilat, bugun, ufuk_gun)
    bas = (f"{T.uzun(bugun)} · {len(s['geciken'])} geciken · {len(s['bugun'])} bugün · "
           f"{len(s['hafta'])} bu hafta")
    parcalar = [bas]
    basliklar = {"geciken": "GECİKEN", "bugun": "BUGÜN", "dikkat": "DİKKAT — iç hedef geçti",
                 "hafta": "BU HAFTA"}
    for k in ("geciken", "bugun", "dikkat", "hafta"):
        if not s[k]:
            continue
        kalemler = [_satir(g, bugun, k) for g in s[k] if g["tur"] != "evrak"]
        kalemler += _evrak_satirlari([g for g in s[k] if g["tur"] == "evrak"], bugun, k)
        kalemler.sort(key=lambda x: x[0])
        parcalar.append(basliklar[k] + "\n" + "\n".join("- " + x[1] for x in kalemler))
    if t["geciken"] or t["yaklasan"]:
        sat = []
        if t["geciken"]:
            sat.append(f"Vadesi geçen: {len(t['geciken'])} kalem · {tl(t['geciken_toplam'])}")
        if t["yaklasan"]:
            sat.append(f"{ufuk_gun} gün içinde: {len(t['yaklasan'])} kalem · {tl(t['yaklasan_toplam'])}")
        parcalar.append("TAHSİLAT\n" + "\n".join("- " + x for x in sat))
    if len(parcalar) == 1:
        parcalar.append(f"Önümüzdeki {ufuk_gun} günde açık iş yok.")
    return "\n\n".join(parcalar)


def sayilar(isler: list[dict], tahsilat: list[dict], bugun: date) -> dict:
    s = siniflandir(isler, bugun)
    t = tahsilat_ozet(tahsilat, bugun)
    return {"geciken": len(s["geciken"]), "bugun": len(s["bugun"]), "dikkat": len(s["dikkat"]),
            "hafta": len(s["hafta"]), "tahsilat_geciken": len(t["geciken"]),
            "tahsilat_geciken_toplam": float(t["geciken_toplam"])}
