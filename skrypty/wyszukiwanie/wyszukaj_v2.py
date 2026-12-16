#!/usr/bin/env python3
"""Wariant „model gesty szuka, Bielik odpowiada” v2 (15.12.2026, po v1 22/36) – wyszukiwanie fragmentow EuroDense-435M.
Decyzje zapisane PRZED wynikami v2 (projekt powstal po obejrzeniu chybien v1 na Q1–Q6, wiec Q1–Q6 to pomiar w probie;
pytania Q7+ wylosowano mechanicznie po zapisaniu tego pliku, a klucz do nich zapisano przed pierwszym uruchomieniem).
Konfiguracje (porownanie; Bielik odpowiada tylko z konfiguracji koncowej E):
  A – powtorka v1: jednostki z naglowkami, zapytanie z preambula „Wedlug skilla X:”, top-5, bez sasiadow, bez kanalu doslownego;
  B – wiersze-naglowki tylko jako kontekst sekcji (nie jako trafienia), preambula usunieta (nazwa skilla sluzy do wyboru skilla);
  C – B + top-10;
  D – C + sasiedzi ±2 SUROWE wiersze pliku (puste pomijane przy wypisaniu; bez filtra 30 zn.); nakladajace sie okna laczone;
  E – D + kanal doslowny: tokeny z tresci pytania = znaki kategorii Unicode So (np. ✅ ⚠ ❌) i flagi --xxx; do 3 z 10 miejsc dla
      wierszy z >=1 tokenem spoza czolowki gestej, porzadek: liczba roznych tokenow malejaco, potem podobienstwo gestego modelu.
Wypisanie (to, co trafia do promptu): kazdy wiersz z numerem („w. N:”); limit 1500 zn. dla wiersza-trafienia, 600 zn. dla
sasiada (ucinane z „ […]”); budzet bloku 12 000 zn. (przy >= 2 zn./token z poprzedniego przebiegu to <= 6000 tokenow; z narzutem
szablonu ok. 1300 i num_predict 4000 miesci sie w num_ctx 12288); okna w kolejnosci najlepszego trafienia, okno niemieszczace sie
w budzecie pomijane (zapisane jako pominiete), nastepne probowane.
Miara: pokrycie kazdego wiersza klucza w wypisanym bloku (czy jest, czy uciety), nie samo „czy cokolwiek trafilo”.
Uzycie: ~/poldense/.venv/bin/python wyszukaj_v2.py KATALOG_SKILLI WYNIK.json KLUCZ.json [KLUCZ2.json ...]
"""
import importlib.util, json, os, re, sys, time, unicodedata
import numpy as np

SK, OUT = os.path.expanduser(sys.argv[1]), sys.argv[2]
PYT = {}
for p in sys.argv[3:]:
    PYT.update(json.load(open(p, encoding="utf-8"))["pytania"])
CAP_HIT, CAP_NB, BUDZET = 1500, 600, 12000
KONF = {"A": dict(nagl=True, pre=True, k=5, w=0, q=0), "B": dict(nagl=False, pre=False, k=5, w=0, q=0),
        "C": dict(nagl=False, pre=False, k=10, w=0, q=0), "D": dict(nagl=False, pre=False, k=10, w=2, q=0),
        "E": dict(nagl=False, pre=False, k=10, w=2, q=3)}
KONCOWA = "E"

sp = importlib.util.spec_from_file_location("eurodense_index", os.path.expanduser("~/enes/eurodense_index.py"))
edi = importlib.util.module_from_spec(sp); sys.modules["eurodense_index"] = edi; sp.loader.exec_module(edi)
edi.enforce_offline()
QP, DP = edi.MODES["retrieval"]
enc = edi.STEncoder(os.path.expanduser("~/models/eurodense-435m"), max_tokens=512, batch_size=32, device="cuda", fp16=True)


def wczytaj(skill):
    """Wszystkie pliki .md skilla (bez CHANGELOG): surowe wiersze + jednostki (>= 30 zn.) z naglowkiem sekcji."""
    base = os.path.join(SK, skill); pliki, jedn = {}, []
    for root, _, files in os.walk(base):
        for fn in sorted(files):
            if not fn.endswith(".md") or fn.upper().startswith("CHANGELOG"):
                continue
            rel = os.path.relpath(os.path.join(root, fn), base)
            L = open(os.path.join(base, rel), encoding="utf-8", errors="replace").read().split("\n")
            pliki[rel] = L; nag = ""
            for i, line in enumerate(L, 1):
                s = line.strip(); jest_nagl = s.startswith("#")
                if jest_nagl:
                    nag = s.strip("# ").strip()
                if len(s) >= 30:
                    jedn.append({"plik": rel, "wiersz": i, "naglowek": nag, "tekst": s, "naglowek_sam": jest_nagl})
    return pliki, jedn


def tokeny_dosl(pyt):
    t = {c for c in pyt if unicodedata.category(c) == "So"}
    t |= set(re.findall(r"--[A-Za-z][\w-]*", pyt))
    return sorted(t)


def utnij(s, cap):
    return s if len(s) <= cap else s[:cap].rstrip() + " […]"


def wypisz(pliki, trafienia, w, naglowki):
    """Okna ±w wokol trafien, polaczone; zwraca blok tekstu, liste okien i pokrycie wierszy."""
    okna = []
    for r, t in enumerate(trafienia):
        L = pliki[t["plik"]]; a, b = max(1, t["wiersz"] - w), min(len(L), t["wiersz"] + w)
        okna.append({"plik": t["plik"], "a": a, "b": b, "ranga": r, "hity": {t["wiersz"]}})
    okna.sort(key=lambda o: (o["plik"], o["a"]))
    scal = []
    for o in okna:
        if scal and scal[-1]["plik"] == o["plik"] and o["a"] <= scal[-1]["b"] + 1:
            p = scal[-1]; p["b"] = max(p["b"], o["b"]); p["ranga"] = min(p["ranga"], o["ranga"]); p["hity"] |= o["hity"]
        else:
            scal.append(dict(o, hity=set(o["hity"])))
    scal.sort(key=lambda o: o["ranga"])
    czesci, wiersze_w_bloku, pominiete, dl = [], {}, [], 0
    for o in scal:
        L = pliki[o["plik"]]; nag = naglowki.get((o["plik"], o["a"]), "")
        zakres = f"wiersz {o['a']}" if o["a"] == o["b"] else f"wiersze {o['a']}–{o['b']}"
        linie = [f"[{len(czesci) + 1}] plik {o['plik']}, {zakres}" + (f" (sekcja: {nag})" if nag else "") + ":"]
        wl = {}
        for n in range(o["a"], o["b"] + 1):
            s = L[n - 1].strip()
            if not s:
                continue
            cap = CAP_HIT if n in o["hity"] else CAP_NB
            linie.append(f"w. {n}: {utnij(s, cap)}"); wl[n] = len(s) > cap
        tekst = "\n".join(linie)
        if dl + len(tekst) + 2 > BUDZET:
            pominiete.append({"plik": o["plik"], "a": o["a"], "b": o["b"], "zn": len(tekst)}); continue
        czesci.append(tekst); dl += len(tekst) + 2
        for n, uc in wl.items():
            wiersze_w_bloku[(o["plik"], n)] = uc
    return "\n\n".join(czesci), wiersze_w_bloku, pominiete


def naglowek_dla(pliki):
    """(plik, wiersz) -> najblizszy naglowek przed wierszem (do opisu okna)."""
    m = {}
    for rel, L in pliki.items():
        nag = ""
        for i, line in enumerate(L, 1):
            s = line.strip()
            if s.startswith("#"):
                nag = s.strip("# ").strip()
            m[(rel, i)] = nag
    return m


t0 = time.time()
wyn = {"decyzje": __doc__.split("Uzycie:")[0].strip(), "konfiguracje": KONF, "koncowa": KONCOWA,
       "limity": {"cap_hit": CAP_HIT, "cap_sasiad": CAP_NB, "budzet_zn": BUDZET}, "pytania": {}}
cache = {}
for qid, q in PYT.items():
    skill = q["zrodlo"]["skill"]
    if skill not in cache:
        pliki, J = wczytaj(skill)
        E = edi.l2_normalise(enc.encode([DP + (j["naglowek"] + "\n" if j["naglowek"] else "") + j["tekst"] for j in J]))
        cache[skill] = (pliki, J, E, naglowek_dla(pliki))
        print(skill, len(J), "jednostek", round(time.time() - t0, 1), "s", flush=True)
    pliki, J, E, NG = cache[skill]
    z = q["zrodlo"]; klucz = [(z["plik"], n) for n in z["wiersze"]]
    tok = tokeny_dosl(q["pytanie"])
    rq = {"tokeny_dosl": tok, "konf": {}}
    for kn, c in KONF.items():
        pyt = q["pytanie"] if c["pre"] else re.sub(r"^Według skilla [\w-]+:\s*", "", q["pytanie"])
        qe = edi.l2_normalise(enc.encode([QP + pyt]))[0]
        sc = E @ qe
        maska = [i for i in range(len(J)) if c["nagl"] or not J[i]["naglowek_sam"]]
        gest = sorted(maska, key=lambda i: -sc[i])
        dosl = []
        if c["q"] and tok:
            kand = [(sum(t in J[i]["tekst"] for t in tok), i) for i in maska]
            kand = [(m, i) for m, i in kand if m > 0]
            gora = set(gest[:c["k"] - c["q"]])
            dosl = [i for m, i in sorted(kand, key=lambda x: (-x[0], -sc[x[1]])) if i not in gora][:c["q"]]
        wyb = gest[:c["k"] - len(dosl)] + dosl
        traf = [dict(plik=J[i]["plik"], wiersz=J[i]["wiersz"], score=round(float(sc[i]), 4),
                     kanal="dosl" if i in dosl else "gest", dosl_tok=sum(t in J[i]["tekst"] for t in tok)) for i in wyb]
        blok, wb, pom = wypisz(pliki, traf, c["w"], NG)
        pokr = {f"{p}:{n}": ("jest" + (" (uciety)" if wb[(p, n)] else "")) if (p, n) in wb else "brak" for p, n in klucz}
        npokr = sum(v != "brak" for v in pokr.values())
        rq["konf"][kn] = {"trafienia": traf, "pokrycie": pokr, "pokryte": npokr, "z": len(klucz), "zn_bloku": len(blok),
                          "pominiete_okna": pom, "blok": blok}
        print(qid, kn, f"pokrycie {npokr}/{len(klucz)}", "| zn", len(blok), "| pominiete", len(pom),
              "| trafienia", [(t["plik"].split("/")[-1], t["wiersz"], t["kanal"][0]) for t in traf], flush=True)
    wyn["pytania"][qid] = rq
wyn["czas_s"] = round(time.time() - t0, 1)
json.dump(wyn, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("zapisano", OUT, wyn["czas_s"], "s")
