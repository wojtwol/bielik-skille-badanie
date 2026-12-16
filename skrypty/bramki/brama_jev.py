#!/usr/bin/env python3
"""Bramka Jeva (TypeSafe) na odpowiedziach Bielika – ten sam stan i te same trzy pytania noul co bramka Basala
(brama_basal.py, pierwsza wersja: pytanie + caly blok v3 + odpowiedz). WW 15.12: „To może bielika połączymy z JEV?”.
Klient: JevClient ze skilla retrieval-eval (trasa typesafe, wersja przypieta, cache na dysku, koszt z metadanych).
Material: tresc skilli WW (nie dokumenty klientow) i odpowiedzi Bielika.
Uzycie: python -I -X utf8 brama_jev.py ZESTAW.json WYSZUKIWANIE.json ODPOWIEDZI.json WYNIK.json [--model jev-1.14.0] [--tylko-dev]
"""
import os, argparse, importlib.util, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

JEV_PY = Path(os.environ.get("JEV_PY", "jev.py"))  # klient Jeva ze skilla retrieval-eval (sciezka w zmiennej JEV_PY)
ap = argparse.ArgumentParser()
ap.add_argument("zestaw"); ap.add_argument("wyszukiwanie"); ap.add_argument("odpowiedzi"); ap.add_argument("out")
ap.add_argument("--model", default="jev-1.14.0"); ap.add_argument("--tylko-dev", action="store_true"); ap.add_argument("--watki", type=int, default=6)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("jev_skill", JEV_PY); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
mod.RETRYABLE = set(mod.RETRYABLE) | {529}
kl = mod.JevClient(route="typesafe", model=a.model, cache_dir=str(Path(a.out).parent / "cache_jev_brama"), timeout=180.0)
Z = {p["id"]: p for p in json.load(open(a.zestaw, encoding="utf-8"))["pozycje"]}
W = json.load(open(a.wyszukiwanie, encoding="utf-8"))["pytania"]
ODP = {w["pytanie"]: w["odpowiedz"] or "" for w in json.load(open(a.odpowiedzi, encoding="utf-8"))["wyniki"]}
PYT = {
    "poparta": {"type": "noul", "instructions": "Czy każde twierdzenie w ODPOWIEDZI MODELU wynika z FRAGMENTÓW SKILLA – "
                "bez dodatków spoza fragmentów i bez sprzeczności z nimi?"},
    "kompletna": {"type": "noul", "instructions": "Czy ODPOWIEDŹ MODELU podaje wszystko, czego FRAGMENTY SKILLA wymagają do "
                  "poprawnej odpowiedzi na PYTANIE – w tym warunki i wyjątki, które go dotyczą?"},
    "rozstrzyga": {"type": "noul", "instructions": "Czy FRAGMENTY SKILLA zawierają odpowiedź na PYTANIE?"},
}
ids = [q for q in Z if (not a.tylko_dev or Z[q]["split"] == "dev")]


def jedno(q):
    p = Z[q]
    stan = (f"PYTANIE:\n{p['pytanie']}\n\nFRAGMENTY SKILLA ({p['skill']}):\n{W[q]['konf']['v3']['blok']}\n\n"
            f"ODPOWIEDŹ MODELU:\n{ODP[q]}")
    t = time.time()
    o = kl.system_one(stan, PYT)
    an = o.get("answers", {})
    return q, {k: {"p_tak": an.get(k, {}).get("noul")} for k in PYT} | {"usage": o.get("usage"), "czas_s": round(time.time() - t, 2)}


wyn = {"model": a.model, "pozycje": {}}
with ThreadPoolExecutor(a.watki) as ex:
    for n, (q, r) in enumerate(ex.map(jedno, ids), 1):
        wyn["pozycje"][q] = r
        if n % 20 == 0:
            print(n, "/", len(ids), flush=True)
wyn["koszt_usd"] = kl.cost_usd()
json.dump(wyn, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("KONIEC", len(ids), "koszt USD", wyn["koszt_usd"])
