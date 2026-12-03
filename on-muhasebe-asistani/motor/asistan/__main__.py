"""Komut satırı: python3 -m asistan <komut> [seçenekler]   (çalışma klasörü: <eklenti>/motor)

  plan      Bir ayın işlerini profil + takvim motorundan üretir
            --ay 2026-12 --profil profil.json [--atla id1,id2] [--ops] [--olusturma ISO]
  brifing   Açık işlerden sabah brifingi
            --bugun 2026-12-03 --isler isler.json [--tahsilat t.json] [--json]
  takvim    Beyanname işlerinden Google Takvim etkinlik tanımları
            --isler isler.json [--ay 2026-12] [--kod ORN1,ORN2] [--mevcut olaylar.json] [--panel-url URL]
  tahsilat  Açık tahsilatların özeti ve yaşlandırması
            --bugun 2026-12-03 --tahsilat t.json [--ufuk 7]
  tatiller  Panelin iş günü hesabı için tam gün tatiller
            --yil 2026 --yil 2027

Girdi dosyaları JSON dizi ya da satır başına bir JSON (db_list çıktısı) olabilir; her kayıt
düz görev, {"id", "data"} ya da {"path", "data"} biçiminde olabilir.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from decimal import Decimal

from . import brifing as B
from . import olay as O
from . import plan as P
from . import tarih as T


def _yaz(x) -> None:
    def ceviri(o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, (set, frozenset)):
            return sorted(o)
        return str(o)
    json.dump(x, sys.stdout, ensure_ascii=False, indent=2, default=ceviri)
    sys.stdout.write("\n")


def yukle(yol: str) -> list[dict]:
    """JSON dizi veya JSONL; her kaydı düz görev sözlüğüne çevirir ("id" alanı eklenir)."""
    with open(yol, encoding="utf-8") as f:
        metin = f.read().strip()
    if not metin:
        return []
    if metin.startswith("["):
        ham = json.loads(metin)
    else:
        ham = [json.loads(s) for s in metin.splitlines() if s.strip().startswith("{")]
    out = []
    for k in ham:
        if isinstance(k.get("data"), dict):
            g = dict(k["data"])
            g.setdefault("id", k.get("id") or (k.get("path") or "").split("/")[-1])
        else:
            g = dict(k)
        out.append(g)
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="asistan", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = p.add_subparsers(dest="komut", required=True)

    s = alt.add_parser("plan")
    s.add_argument("--ay", required=True, help="YYYY-AA")
    s.add_argument("--profil", required=True)
    s.add_argument("--sablon")
    s.add_argument("--atla", default="", help="Panelde zaten olan görev kimlikleri, virgülle")
    s.add_argument("--ops", action="store_true", help="db_write işlem grupları olarak yaz")
    s.add_argument("--olusturma", help="Plan kaydına yazılacak zaman (ISO); verilmezse şimdi")

    s = alt.add_parser("brifing")
    s.add_argument("--bugun", required=True)
    s.add_argument("--isler", required=True)
    s.add_argument("--tahsilat")
    s.add_argument("--ufuk", type=int, default=7)
    s.add_argument("--json", action="store_true", help="Metin yerine sınıflar ve sayılar")

    s = alt.add_parser("takvim")
    s.add_argument("--isler", required=True)
    s.add_argument("--ay")
    s.add_argument("--kod", default="", help="Yalnız bu kodlar (virgülle)")
    s.add_argument("--mevcut", help="Takvimdeki etkinlikler: [{summary, date}]")
    s.add_argument("--panel-url")
    s.add_argument("--sablon")
    s.add_argument("--ic-hedef-yok", action="store_true")

    s = alt.add_parser("tahsilat")
    s.add_argument("--bugun", required=True)
    s.add_argument("--tahsilat", required=True)
    s.add_argument("--ufuk", type=int, default=7)

    s = alt.add_parser("tatiller")
    s.add_argument("--yil", type=int, action="append", required=True)

    a = p.parse_args(argv)

    if a.komut == "plan":
        with open(a.profil, encoding="utf-8") as f:
            profil = json.load(f)
        sablon = P.sablon_yukle(a.sablon)
        atla = {x.strip() for x in a.atla.split(",") if x.strip()}
        gorevler, uyari = P.ay_plani(a.ay, profil, sablon, atla)
        for u in uyari:
            print("UYARI:", u, file=sys.stderr)
        if a.ops:
            zaman = a.olusturma or datetime.now(timezone.utc).isoformat(timespec="seconds")
            _yaz(P.yazma_islemleri(gorevler, a.ay, zaman))
        else:
            _yaz([dict(g, id=P.gorev_id(g)) for g in gorevler])
        return 0

    if a.komut == "brifing":
        bugun = date.fromisoformat(a.bugun)
        isler = yukle(a.isler)
        tahsilat = yukle(a.tahsilat) if a.tahsilat else []
        if a.json:
            s_ = B.siniflandir(isler, bugun, a.ufuk)
            _yaz({"sayilar": B.sayilar(isler, tahsilat, bugun),
                  "siniflar": {k: [g.get("id") for g in v] for k, v in s_.items()}})
        else:
            print(B.metin(isler, tahsilat, bugun, a.ufuk))
        return 0

    if a.komut == "takvim":
        isler = yukle(a.isler)
        mevcut = []
        if a.mevcut:
            with open(a.mevcut, encoding="utf-8") as f:
                mevcut = json.load(f)
        kodlar = {x.strip() for x in a.kod.split(",") if x.strip()} or None
        _yaz(O.olaylar(isler, P.sablon_yukle(a.sablon), a.ay, kodlar, mevcut, a.panel_url,
                       ic_hedef=not a.ic_hedef_yok))
        return 0

    if a.komut == "tahsilat":
        print(B.tahsilat_metni(yukle(a.tahsilat), date.fromisoformat(a.bugun), a.ufuk))
        return 0

    if a.komut == "tatiller":
        _yaz(T.tam_tatiller(a.yil))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
