"""Tarih yardımcıları.

Beyanname son günleri ve resmî tatil kayması tek kaynaktan gelir: muhasebe-agent
eklentisinin `motor/muhasebe/takvim.py` modülü. Bu dosya onu kopyalamaz; yerini bulur ve
içe aktarır. Böylece tatil listesi veya kural orada güncellendiğinde burası da güncellenir.
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
AY_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
GUN_KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
# "… Pazartesi'ye kaydı" gibi cümleler için yönelme eki
GUN_YONELME = ["Pazartesi'ye", "Salı'ya", "Çarşamba'ya", "Perşembe'ye", "Cuma'ya",
               "Cumartesi'ye", "Pazar'a"]


def _aday_yollar():
    env = os.environ.get("MUHASEBE_AGENT_MOTOR")
    if env:
        yield Path(env)
    eklentiler = Path.home() / ".claude" / "plugins"
    if eklentiler.exists():
        yield from sorted(eklentiler.glob("**/muhasebe-agent/motor"))
    # Geliştirme düzeni: iki eklenti aynı klasörde yan yana
    yield Path(__file__).resolve().parents[3] / "muhasebe-agent" / "motor"


@lru_cache(maxsize=1)
def takvim_modulu():
    """muhasebe-agent takvim modülünü döndürür; bulunamazsa anlaşılır hatayla durur."""
    for yol in _aday_yollar():
        if (yol / "muhasebe" / "takvim.py").exists():
            if str(yol) not in sys.path:
                sys.path.insert(0, str(yol))
            from muhasebe import takvim  # noqa: PLC0415  (yol çalışma anında eklenir)
            return takvim
    raise SystemExit(
        "muhasebe-agent eklentisinin takvim motoru bulunamadı. Eklentiyi kurun ya da "
        "MUHASEBE_AGENT_MOTOR=<muhasebe-agent>/motor ortam değişkenini verin.")


def is_gunu_mu(t: date) -> bool:
    return takvim_modulu().is_gunu_mu(t)


def ileri_kaydir(t: date) -> date:
    """Hafta sonu / tam gün tatilse sonraki iş gününe (VUK 18 mantığı)."""
    return takvim_modulu().kaydir(t)


def geri_kaydir(t: date) -> date:
    """Hafta sonu / tam gün tatilse önceki iş gününe (iç hedef ve yıl sonu işleri için)."""
    while not is_gunu_mu(t):
        t -= timedelta(days=1)
    return t


def tam_tatiller(yillar: list[int]) -> list[dict]:
    """Panelin iş günü hesabı için tam gün tatiller (yarım gün arifeler hariç)."""
    out = []
    for t, (ad, tur) in sorted(takvim_modulu().tatiller().items()):
        if t.year in yillar and tur == "tam":
            out.append({"tarih": t.isoformat(), "ad": ad})
    return out


def ay_ekle(ay: str, n: int) -> str:
    y, a = map(int, ay.split("-"))
    a2 = a - 1 + n
    return f"{y + a2 // 12}-{a2 % 12 + 1:02d}"


def ay_adi(ay: str) -> str:
    y, a = map(int, ay.split("-"))
    return f"{AYLAR[a - 1]} {y}"


def donem_adi(donem: str) -> str:
    """'2026/11' → 'Kasım 2026'; başka biçimler olduğu gibi döner."""
    parca = donem.split("/")
    if len(parca) == 2 and parca[0].isdigit() and parca[1].isdigit():
        return f"{AYLAR[int(parca[1]) - 1]} {parca[0]}"
    return donem


def uzun(t: date) -> str:
    """3 Aralık 2026 Perşembe"""
    return f"{t.day} {AYLAR[t.month - 1]} {t.year} {GUNLER[t.weekday()]}"


def kisa(t: date) -> str:
    """3 Ara"""
    return f"{t.day} {AY_KISA[t.month - 1]}"


def gun_ay(t: date) -> str:
    """26 Aralık"""
    return f"{t.day} {AYLAR[t.month - 1]}"
