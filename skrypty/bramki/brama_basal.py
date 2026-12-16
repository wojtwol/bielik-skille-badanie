#!/usr/bin/env python3
"""Krok 3 – bramka Basala na odpowiedziach Bielika v3s (zestaw v1, ziarno 1). Decyzje zapisane PRZED uruchomieniem:
- stan (state): PYTANIE + FRAGMENTY SKILLA (blok v3, ten sam, ktory dostal Bielik) + ODPOWIEDZ MODELU;
- trzy pytania noul (prawdopodobienstwo „tak”):
  poparta   – czy kazde twierdzenie odpowiedzi wynika z fragmentow, bez dodatkow i sprzecznosci;
  kompletna – czy odpowiedz podaje wszystko, czego fragmenty wymagaja do odpowiedzi (warunki, wyjatki);
  rozstrzyga – czy fragmenty w ogole zawieraja odpowiedz na pytanie;
- wynik bramki (glowny): s = min(p_poparta, p_kompletna); do Claude idzie odpowiedz z najnizszym s;
- miara: pole pod krzywa ROC s wobec oceny merytorycznej sedziow (ocena3, 117 pozycji; osobno robocze i testowe) oraz
  odsetek zlapanych porazek przy odeslaniu 20 / 30 / 45% pytan; kryterium sukcesu: AUC >= 0,70 i przy 30% odeslan
  >= 50% porazek (losowo 30%);
- Basal 3.0.3, basal-3.0-max-FP8, --mode fp8 --llama-graph on (stan czytany dwukierunkowo do 4096 tokenow, dluzszy –
  jednokierunkowo), jedno zapytanie naraz; zapisywane: prawdopodobienstwa, confidence, usage (tokeny, truncated).
Uzycie (na Sparku): python3 brama_basal.py zestaw_v1.json wyszukiwanie_v3.json odp_v3s_ziarno1.json WYNIK.json [URL]
"""
import json, sys, time, urllib.request

Z = {p["id"]: p for p in json.load(open(sys.argv[1], encoding="utf-8"))["pozycje"]}
W = json.load(open(sys.argv[2], encoding="utf-8"))["pytania"]
ODP = {w["pytanie"]: w["odpowiedz"] or "" for w in json.load(open(sys.argv[3], encoding="utf-8"))["wyniki"]}
OUT = sys.argv[4]; URL = sys.argv[5] if len(sys.argv) > 5 else "http://127.0.0.1:8091"
PYT = {
    "poparta": {"type": "noul", "instructions": "Czy każde twierdzenie w ODPOWIEDZI MODELU wynika z FRAGMENTÓW SKILLA – "
                "bez dodatków spoza fragmentów i bez sprzeczności z nimi?"},
    "kompletna": {"type": "noul", "instructions": "Czy ODPOWIEDŹ MODELU podaje wszystko, czego FRAGMENTY SKILLA wymagają do "
                  "poprawnej odpowiedzi na PYTANIE – w tym warunki i wyjątki, które go dotyczą?"},
    "rozstrzyga": {"type": "noul", "instructions": "Czy FRAGMENTY SKILLA zawierają odpowiedź na PYTANIE?"},
}


def post(body):
    req = urllib.request.Request(URL + "/v1/systemone", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))


wyn = {"decyzje": __doc__.split("Uzycie")[0].strip(), "pozycje": {}}
t0 = time.time()
for i, (q, p) in enumerate(Z.items()):
    stan = (f"PYTANIE:\n{p['pytanie']}\n\nFRAGMENTY SKILLA ({p['skill']}):\n{W[q]['konf']['v3']['blok']}\n\n"
            f"ODPOWIEDŹ MODELU:\n{ODP[q]}")
    t = time.time()
    try:
        r = post({"state": stan, "questions": PYT})
        a = r.get("answers", {})
        wyn["pozycje"][q] = {k: {"p_tak": a.get(k, {}).get("noul"), "confidence": a.get(k, {}).get("confidence")} for k in PYT}
        wyn["pozycje"][q]["usage"] = r.get("usage"); wyn["pozycje"][q]["truncated"] = r.get("truncated")
        wyn["pozycje"][q]["czas_s"] = round(time.time() - t, 2)
    except Exception as e:
        wyn["pozycje"][q] = {"blad": repr(e)[:300]}
    x = wyn["pozycje"][q]
    print(time.strftime("%T"), i + 1, q, {k: (round(x[k]["p_tak"], 3) if isinstance(x.get(k), dict) and x[k]["p_tak"] is not None else None)
                                         for k in PYT} if "blad" not in x else x["blad"], x.get("czas_s"), flush=True)
    json.dump(wyn, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
wyn["czas_s"] = round(time.time() - t0, 1)
json.dump(wyn, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("KONIEC", wyn["czas_s"], "s")
