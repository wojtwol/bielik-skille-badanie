#!/usr/bin/env python3
"""Ramie A4 (PREREJESTRACJA.md): Claude Sonnet z tymi samymi fragmentami co A2 (blok wyszukaj_v3.py), to samo polecenie
systemowe i ten sam uklad wiadomosci co odpowiedz_v3s.py. Neutralne identyfikatory zadan (Z001...) w losowej kolejnosci
(ziarno 20261216), mapa osobno – podagent nie widzi id pytan (w v1 przedrostek NA zdradzal pytania bez odpowiedzi).
Wynik: 3 pliki zadan po ok. 40 + mapa_a4.json.
Uzycie: python -X utf8 buduj_a4.py zestaw_v2.json wyszukiwanie_v3_A2.json ODPOWIEDZ_V3S.py
"""
import json, random, re, sys

Z = json.load(open(sys.argv[1], encoding="utf-8"))["pozycje"]
W = json.load(open(sys.argv[2], encoding="utf-8"))["pytania"]
src = open(sys.argv[3], encoding="utf-8").read()
SYS = "".join(re.findall(r'"(.*?)"', re.search(r"SYS = \((.*?)\)\n", src, re.S).group(1)))
rng = random.Random(20261216)
ids = [p["id"] for p in Z]; rng.shuffle(ids)
P = {p["id"]: p for p in Z}
mapa = {f"Z{i+1:03d}": q for i, q in enumerate(ids)}
for k in range(3):
    czesc = list(mapa.items())[k::3]
    out = [f"# Zadania (część {k+1}/3) – odpowiedz jako asystent\n\n## Polecenie systemowe (obowiązuje przy każdym zadaniu)\n\n{SYS}\n"]
    for z, q in czesc:
        p = P[q]
        user = f"Fragmenty skilla {p['skill']} (każdy z oznaczeniem [Fn], plikiem i wierszami):\n\n{W[q]['konf']['v3']['blok']}\n\nPytanie: {p['pytanie']}"
        out.append(f"\n\n=== ZADANIE {z} ===\n\n{user}\n\n=== KONIEC ZADANIA {z} ===")
    open(f"zadania_a4_{k+1}.md", "w", encoding="utf-8").write("\n".join(out))
    print(k + 1, len(czesc), "zadan", sum(len(x) for x in out) // 1000, "tys. zn.")
json.dump(mapa, open("mapa_a4.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
