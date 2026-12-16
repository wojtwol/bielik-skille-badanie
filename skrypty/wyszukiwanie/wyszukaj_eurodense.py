#!/usr/bin/env python3
"""Wariant „model gesty szuka, Bielik odpowiada” (15.12.2026) – etap 1: wyszukiwanie fragmentow skilli EuroDense-435M.
Decyzje zapisane przed wynikami: jednostka = niepusty wiersz pliku .md (>= 30 zn.) poprzedzony najblizszym naglowkiem;
bez CHANGELOG.md (historia zmian, nie reguly); wyszukiwanie tylko w skillu z pytania; top-5; zapytanie = tresc pytania
z prefiksem trybu 'retrieval' indeksera sparkd (~/enes/eurodense_index.py, ta sama sciezka ladowania co bazy hudoc-es).
Recall: czy wiersz z klucza jest w top-5. Proces konczy sie po zapisaniu wyniku (nie wspolistnieje z vLLM).
Uzycie: ~/poldense/.venv/bin/python wyszukaj_eurodense.py KATALOG_SKILLI klucz_skille.json WYNIK.json
"""
import importlib.util, json, os, sys, time
import numpy as np

SK, KLUCZ, OUT = os.path.expanduser(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
K = 5
sp = importlib.util.spec_from_file_location("eurodense_index", os.path.expanduser("~/enes/eurodense_index.py"))
edi = importlib.util.module_from_spec(sp); sys.modules["eurodense_index"] = edi; sp.loader.exec_module(edi)
edi.enforce_offline()
QP, DP = edi.MODES["retrieval"]
enc = edi.STEncoder(os.path.expanduser("~/models/eurodense-435m"), max_tokens=512, batch_size=32, device="cuda", fp16=True)


def jednostki(skill):
    base = os.path.join(SK, skill); out = []
    for root, _, files in os.walk(base):
        for fn in sorted(files):
            if not fn.endswith(".md") or fn.upper().startswith("CHANGELOG"):
                continue
            rel = os.path.relpath(os.path.join(root, fn), base); nag = ""
            for i, line in enumerate(open(os.path.join(base, rel), encoding="utf-8", errors="replace"), 1):
                s = line.rstrip("\n")
                if s.lstrip().startswith("#"):
                    nag = s.strip("# ").strip()
                if len(s.strip()) >= 30:
                    out.append({"plik": rel, "wiersz": i, "naglowek": nag, "tekst": s.strip()})
    return out


t0 = time.time(); wyn = {"decyzje": __doc__.split("Uzycie:")[0].strip(), "k": K, "pytania": {}}
indeks = {}
for qid, q in KLUCZ["pytania"].items():
    skill = q["zrodlo"]["skill"]
    if skill not in indeks:
        J = jednostki(skill)
        E = edi.l2_normalise(enc.encode([DP + (j["naglowek"] + "\n" if j["naglowek"] else "") + j["tekst"] for j in J]))
        indeks[skill] = (J, E); print(skill, len(J), "jednostek", round(time.time() - t0, 1), "s", flush=True)
    J, E = indeks[skill]
    qe = edi.l2_normalise(enc.encode([QP + q["pytanie"]]))[0]
    sc = E @ qe; top = np.argsort(-sc)[:K]
    frag = [dict(J[i], score=round(float(sc[i]), 4)) for i in top]
    z = q["zrodlo"]
    trafione = [f["wiersz"] for f in frag if f["plik"] == z["plik"] and f["wiersz"] in z["wiersze"]]
    wyn["pytania"][qid] = {"fragmenty": frag, "trafione_wiersze_klucza": trafione, "recall_hit": bool(trafione)}
    print(qid, "| trafione wiersze klucza:", trafione, "| top:", [(f["plik"], f["wiersz"], f["score"]) for f in frag], flush=True)
wyn["czas_s"] = round(time.time() - t0, 1)
json.dump(wyn, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
