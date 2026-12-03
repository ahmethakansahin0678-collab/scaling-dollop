"""Google Takvim etkinlikleri: paneldeki beyanname işlerinden son gün ve iç hedef etkinlikleri.

Biçim muhasebe-agent'ın vergi-takvimi becerisiyle aynıdır:
  "[Kod] [Yükümlülük + Yükümlülük] Son Tarihi — [Dönem]"
Takvimde aynı gün, aynı kodla ve aynı yükümlülüğü anan bir "Son Tarihi" etkinliği varsa
o yükümlülük için yeni etkinlik üretilmez (muhasebe-agent önceden eklemiş olabilir).
İç hedef etkinlikleri mükellefleri birleştirir: "İç hedef: ORN1·ORN2 KDV hazır — son gün 28 Ara" (kodlar alfabetik).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date

from . import tarih as T

# Tüm gün etkinliğinde hatırlatma dakikası gün başından (00:00) geriye sayılır:
# 3 gün önce 09:00 = 3*1440 - 540; 1 gün önce 09:00 = 1440 - 540
UC_GUN_ONCE_0900 = 3780
BIR_GUN_ONCE_0900 = 900
IC_HEDEF_RENK = "5"  # Google Takvim "Muz" sarısı


def donem_etiketi(donem: str) -> str:
    parca = donem.split("/")
    if len(parca) == 2 and all(p.isdigit() for p in parca):
        return f"{T.donem_adi(donem)} Dönemi"
    if donem.isdigit():
        return f"{donem} Hesap Dönemi"
    return donem


def _kayma_cumlesi(g: dict) -> str:
    son = date.fromisoformat(g["son_gun"])
    ad = g.get("resmi_ad") or g["baslik"]
    if g.get("kaydi") and g.get("standart"):
        std = date.fromisoformat(g["standart"])
        neden = g.get("neden") or ""
        ek = f" — {neden}" if neden and neden != "hafta sonu" else ""
        return (f"{ad}: standart {T.gun_ay(std)} ({T.GUNLER[std.weekday()]}) → "
                f"{T.gun_ay(son)} {T.GUN_YONELME[son.weekday()]} kaydı{ek}.")
    return f"{ad}: {T.gun_ay(son)} (standart)."


def _var_mi(mevcut: list[dict], gun: str, kod: str, anahtar: str) -> bool:
    for e in mevcut:
        ozet = (e.get("summary") or "").lower()
        if e.get("date") == gun and ozet.startswith(kod.lower() + " ") \
                and "son tarihi" in ozet and anahtar in ozet:
            return True
    return False


def olaylar(isler: list[dict], sablon: dict, ay: str | None = None, kodlar: set[str] | None = None,
            mevcut: list[dict] | None = None, panel_url: str | None = None,
            ic_hedef: bool = True) -> list[dict]:
    """Oluşturulacak etkinlik tanımları. `mevcut`: takvimdeki etkinlikler [{summary, date}]."""
    mevcut = mevcut or []
    beyan = [g for g in isler
             if g.get("tur") == "beyanname" and g.get("durum") != "gerek_yok"
             and (ay is None or g.get("ay") == ay) and (not kodlar or g.get("mukellef") in kodlar)]
    sb = sablon["beyanname"]

    def etiket(g):
        return sb.get(g["kalem"], {}).get("takvim", g["baslik"])

    def anahtar(g):
        return sb.get(g["kalem"], {}).get("anahtar", g["baslik"].lower())

    alt = "\n\nÖn Muhasebe Asistanı tarafından eklendi. GİB/SGK süre uzatma duyurusunu kontrol edin."
    if panel_url:
        alt = f"\n\nPanelde işaretleyin: {panel_url}" + alt

    out: list[dict] = []
    son_gun_grup: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for g in beyan:
        if not _var_mi(mevcut, g["son_gun"], g["mukellef"], anahtar(g)):
            son_gun_grup[(g["son_gun"], g["mukellef"])].append(g)
    for (gun, kod), gs in sorted(son_gun_grup.items()):
        gs.sort(key=lambda g: g.get("sira", 900))
        donemler = list(dict.fromkeys(donem_etiketi(g["donem"]) for g in gs))
        satirlar = [_kayma_cumlesi(g) for g in gs]
        icler = sorted({g["ic_hedef"] for g in gs if g.get("ic_hedef")})
        if icler:
            satirlar.append("İç hedef: " + ", ".join(T.gun_ay(date.fromisoformat(i)) for i in icler) + ".")
        satirlar += [f"Not: {g['not'].rstrip()}" + ("" if g["not"].rstrip()[-1:] in ".!?" else ".")
                     for g in gs if g.get("not", "").strip()]
        out.append({
            "tur": "son_gun", "tarih": gun,
            "summary": f"{kod} {' + '.join(etiket(g) for g in gs)} Son Tarihi — {' / '.join(donemler)}",
            "description": "\n".join(satirlar) + alt,
            "hatirlatma": [UC_GUN_ONCE_0900, BIR_GUN_ONCE_0900], "renk": None,
            "gorevler": [f"{g['ay']}_{g['mukellef']}_{g['kalem']}" for g in gs],
        })

    if ic_hedef:
        ic_grup: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for g in beyan:
            if g.get("ic_hedef"):
                ic_grup[(g["ic_hedef"], g["son_gun"])].append(g)
        for (ic, son), gs in sorted(ic_grup.items()):
            gs.sort(key=lambda g: (g.get("sira", 900), g["mukellef"]))
            kodlar_ = list(dict.fromkeys(g["mukellef"] for g in sorted(gs, key=lambda g: g["mukellef"])))
            adlar = list(dict.fromkeys(etiket(g) for g in gs))
            son_t = date.fromisoformat(son)
            satirlar = [f"{g['mukellef']} · {g.get('resmi_ad') or g['baslik']} — {donem_etiketi(g['donem'])}"
                        for g in gs]
            out.append({
                "tur": "ic_hedef", "tarih": ic,
                "summary": f"İç hedef: {'·'.join(kodlar_)} {' + '.join(adlar)} hazır — son gün {T.kisa(son_t)}",
                "description": ("Bu tarihte hazır olsun; son gün " + T.uzun(son_t) + ".\n"
                                + "\n".join(satirlar) + alt),
                "hatirlatma": [BIR_GUN_ONCE_0900], "renk": IC_HEDEF_RENK,
                "gorevler": [f"{g['ay']}_{g['mukellef']}_{g['kalem']}" for g in gs],
            })
    out.sort(key=lambda o: (o["tarih"], o["tur"] != "ic_hedef", o["summary"]))
    return out
