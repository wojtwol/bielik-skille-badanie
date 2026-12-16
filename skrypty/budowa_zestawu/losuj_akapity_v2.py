#!/usr/bin/env python3
"""Zestaw TESTOWY v2 „Bielik + skille” (15.12.2026, PREREJESTRACJA.md; WW: „Ruszaj z tym projektem”) – losowanie akapitow.
Ta sama regula co v1 (ponizej), z roznicami: ziarno 2026121602; wykluczone takze wszystkie akapity wylosowane do v1 (156, z
odrzuconymi i zapasowymi – plik akapity.json v1), identyfikatory z przedrostkiem T (np. TPLG00); caly zestaw jest testowy.
Regula zapisana PRZED losowaniem.
Migawka: zestaw/skille/ (manifest_skille.json, sha256 kazdego pliku). Skille i kwoty pytan z odpowiedzia (razem 104):
  polish-legal-grounding 30, woloszyk-method 24, en-pl-legal-translator 18, legal-translation-verifier 18, completeness-gate 14.
  Do tego 16 pytan bez odpowiedzi w skillu (osobny krok) – razem 120.
Jednostka = akapit: kolejne niepuste wiersze poza blokiem ``` (sledzone otwarcie i zamkniecie), bez naglowkow (#), wierszy
  tabel (|) i linii poziomych; element listy („- ”, „* ”, „1. ”) zaczyna nowy akapit, wiersz wciety bez znacznika listy
  dolacza do poprzedniego. Akapit >= 150 zn. tekstu.
Wylaczone pliki: CHANGELOG*, sciezki z /fixtures/, /evals/, /tests/; woloszyk-method/corrections/log.md (dziennik korekt,
  ktory moze nadpisywac reguly bazowe – zostaje w korpusie wyszukiwania, ale nie jest zrodlem pytan).
Wylaczone akapity: nachodzace na wiersze kluczy Q1–Q10 (klucz_skille.json, klucz_holdout.json) z marginesem ±3 wiersze.
Losowanie: random.Random(202612153); per skill losowanie bez zwracania z waga min(dlugosc, 1500); kolejnosc losowania = kolejnosc
  pierwszenstwa; wylosowane 1,5 x kwota (zapas na odrzucenia, kazde z powodem w kluczu).
Podzial i styl przypisane PRZED pisaniem pytan, wedlug pozycji w kolejnosci skilla: pozycja % 3 == 0 -> split „dev” (robocze),
  pozostale -> „test”; (pozycja // 3) % 3 == 0 -> styl „sytuacyjne” (pytanie opisuje sytuacje, nie nazywa reguly), pozostale
  -> „bezposrednie”. Odrzucenie akapitu nie przesuwa etykiet nastepnych.
Uzycie: python -X utf8 losuj_akapity_v2.py KATALOG_SKILLI KLUCZ_Q1_Q6 KLUCZ_Q7_Q10 WYNIK.json AKAPITY_V1.json
"""
import json, os, random, re, sys

SK, OUT = sys.argv[1], sys.argv[4]
KW = {"polish-legal-grounding": 30, "woloszyk-method": 24, "en-pl-legal-translator": 18, "legal-translation-verifier": 18,
      "completeness-gate": 14}
SKROT = {"polish-legal-grounding": "PLG", "woloszyk-method": "WM", "en-pl-legal-translator": "ENPL", "legal-translation-verifier": "LTV", "completeness-gate": "CG"}
WYKL_PLIKI = {("woloszyk-method", "corrections/log.md")}
zajete = {}
for p in sys.argv[2:4]:
    for q in json.load(open(p, encoding="utf-8"))["pytania"].values():
        z = q["zrodlo"]
        zajete.setdefault((z["skill"], z["plik"]), set()).update(n + d for n in z["wiersze"] for d in range(-3, 4))
V1 = json.load(open(sys.argv[5], encoding="utf-8"))["akapity"]
for a in V1:
    zajete.setdefault((a["skill"], a["plik"]), set()).update(range(a["od"], a["do"] + 1))
LISTA = re.compile(r"^\s*([-*+]|\d+[.)])\s+")


def akapity(skill, rel, L):
    out, cur, kod = [], None, False
    def zamknij():
        nonlocal cur
        if cur and len(cur["tekst"]) >= 150:
            out.append(cur)
        cur = None
    for i, line in enumerate(L, 1):
        s = line.rstrip()
        if s.lstrip().startswith("```"):
            zamknij(); kod = not kod; continue
        if kod or not s.strip() or s.lstrip().startswith(("#", "|")) or re.fullmatch(r"\s*([-*_]\s*){3,}", s):
            zamknij(); continue
        if LISTA.match(s) or cur is None:
            zamknij(); cur = {"skill": skill, "plik": rel, "od": i, "do": i, "tekst": s.strip()}
        else:
            cur["do"] = i; cur["tekst"] += " " + s.strip()
    zamknij()
    return out


rng = random.Random(2026121602)
wynik = {"regula": __doc__.split("Uzycie:")[0].strip(), "kwoty": KW, "akapity": []}
for skill, kw in KW.items():
    pula = []
    for root, _, files in os.walk(os.path.join(SK, skill)):
        for fn in sorted(files):
            rel = os.path.relpath(os.path.join(root, fn), os.path.join(SK, skill)).replace("\\", "/")
            if not fn.endswith(".md") or fn.upper().startswith("CHANGELOG") or (skill, rel) in WYKL_PLIKI \
                    or any(x in "/" + rel for x in ("/fixtures/", "/evals/", "/tests/")):
                continue
            L = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read().split("\n")
            for a in akapity(skill, rel, L):
                if not set(range(a["od"], a["do"] + 1)) & zajete.get((skill, rel), set()):
                    pula.append(a)
    pula.sort(key=lambda a: (a["plik"], a["od"]))
    n = int(kw * 1.5 + 0.5); wyb = []
    wagi = [min(len(a["tekst"]), 1500) for a in pula]
    idx = list(range(len(pula)))
    for _ in range(min(n, len(pula))):
        k = rng.choices(range(len(idx)), weights=[wagi[j] for j in idx])[0]
        wyb.append(pula[idx.pop(k)])
    for pos, a in enumerate(wyb):
        a.update(pozycja=pos, split="dev" if pos % 3 == 0 else "test", styl="sytuacyjne" if (pos // 3) % 3 == 0 else "bezposrednie",
                 id=f"T{SKROT[skill]}{pos:02d}")
    wynik["akapity"] += wyb
    print(f"{skill}: pula {len(pula)} akapitow, wylosowano {len(wyb)} (kwota {kw})", flush=True)
json.dump(wynik, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("razem", len(wynik["akapity"]))
