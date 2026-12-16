#!/usr/bin/env python3
"""Pokrycie tresci w bloku promptu (bez Bielika): dla kazdego twierdzenia – czy jego doslowny cytat jest w bloku konfiguracji
(domyslnie E z wyszukaj_v2.py). Blok normalizowany: usuniete prefiksy „w. N: ” i naglowki okien „[n] plik …:”, wiersze
sklejone spacja, biale znaki scalone, „ […]” (uciecie) zostaje – cytat przeciety ucieciem liczy sie jako NIEpokryty.
Miara niezalezna od jednostki (wiersz / akapit / karta) i od duplikatow (wystarczy jedno wystapienie cytatu).
Uzycie: python -X utf8 pokrycie_zestaw.py zestaw_v1.json wyszukiwanie.json [KONF] -> wydruk + pokrycie_<KONF>.json
"""
import json, re, sys

Z = json.load(open(sys.argv[1], encoding="utf-8"))["pozycje"]; W = json.load(open(sys.argv[2], encoding="utf-8"))["pytania"]
K = sys.argv[3] if len(sys.argv) > 3 else "E"


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def blok_norm(b):
    linie = []
    for l in b.split("\n"):
        if re.match(r"^\[F?\d+\] plik ", l):
            linie.append("\n"); continue
        linie.append(re.sub(r"^w\. \d+: ", "", l))
    return norm(" ".join(linie))


wyn, agg = {}, {}
for p in Z:
    if p["bez_odpowiedzi"]:
        continue
    b = blok_norm(W[p["id"]]["konf"][K]["blok"])
    tw = {t["id"]: (norm(t["cytat"]) in b) for t in p["twierdzenia"]}
    pyt = [t["id"] for t in p["twierdzenia"] if t["rola"] == "pytane"]
    r = {"pytane_pokryte": sum(tw[i] for i in pyt), "pytane": len(pyt), "wszystkie_pokryte": sum(tw.values()),
         "wszystkie": len(tw), "zn_bloku": len(W[p["id"]]["konf"][K]["blok"])}
    wyn[p["id"]] = r
    for klucz in (p["split"], p["skill"], "razem"):
        a = agg.setdefault(klucz, {"poz": 0, "pyt_pok": 0, "pyt": 0, "poz_pelne": 0, "poz_zero": 0})
        a["poz"] += 1; a["pyt_pok"] += r["pytane_pokryte"]; a["pyt"] += r["pytane"]
        a["poz_pelne"] += r["pytane_pokryte"] == r["pytane"]; a["poz_zero"] += r["pytane_pokryte"] == 0
json.dump({"konf": K, "pozycje": wyn, "agregaty": agg}, open(f"pokrycie_{K}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, a in agg.items():
    print(f"{k:28s} pozycji {a['poz']:3d} | pytane pokryte {a['pyt_pok']}/{a['pyt']} ({100*a['pyt_pok']/max(1,a['pyt']):.0f}%)"
          f" | wszystkie pytane w bloku {a['poz_pelne']} | zadne {a['poz_zero']}")
