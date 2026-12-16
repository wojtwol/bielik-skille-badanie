#!/usr/bin/env python3
"""Kontrola kodem pozycji zestawu (przed slepa kontrola i zamrozeniem).
- cytat: doslowny podciag akapitu (biale znaki scalone) ORAZ wszystkie miejsca w migawce skilla (plik + wiersz), gdzie stoi
  ten sam cytat (miara pokrycia nie zalezy od jednostki: cytat w bloku promptu = pokryte; duplikaty sie licza);
- >= 1 twierdzenie „pytane”, <= 4; pytanie bez nazwy skilla;
- przeciek brzmienia: najdluzszy wspolny ciag slow pytania i cytatow (>= 5 slow = ostrzezenie);
- pytania bez odpowiedzi: terminy kontrolne ponownie w calej migawce skilla (bez CHANGELOG) – liczba trafien.
Uzycie: python -X utf8 walidacja.py  (w katalogu zestaw/) -> walidacja.json + wydruk
"""
import json, os, re, glob

A = {a["id"]: a for a in json.load(open("akapity_v2.json", encoding="utf-8"))["akapity"]}
KW = json.load(open("akapity_v2.json", encoding="utf-8"))["kwoty"]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


_PLIKI = {}


def pliki(skill):
    if skill not in _PLIKI:
        acc = []
        for root, _, files in os.walk(os.path.join("..", "skille", skill)):
            for fn in sorted(files):
                if fn.endswith(".md") and not fn.upper().startswith("CHANGELOG"):
                    p = os.path.join(root, fn); L = open(p, encoding="utf-8", errors="replace").read().split("\n")
                    # tekst znormalizowany + mapa offset -> numer wiersza
                    buf, mapa = [], []
                    for i, l in enumerate(L, 1):
                        t = norm(l)
                        if not t:
                            continue
                        if buf:
                            buf.append(" "); mapa.append(i)
                        buf.append(t); mapa.extend([i] * len(t))
                    acc.append((os.path.relpath(p, os.path.join("..", "skille", skill)).replace("\\", "/"), "".join(buf), mapa))
        _PLIKI[skill] = acc
    return _PLIKI[skill]


def miejsca(skill, cytat):
    c = norm(cytat); out = []
    for rel, txt, mapa in pliki(skill):
        k = txt.find(c)
        while k >= 0:
            out.append({"plik": rel, "od": mapa[k], "do": mapa[min(k + len(c) - 1, len(mapa) - 1)]})
            k = txt.find(c, k + 1)
    return out


def wspolny_ciag(a, b):
    A_, B_ = re.findall(r"\w+", a.lower()), re.findall(r"\w+", b.lower()); best = 0
    for i in range(len(A_)):
        for j in range(len(B_)):
            k = 0
            while i + k < len(A_) and j + k < len(B_) and A_[i + k] == B_[j + k]:
                k += 1
            best = max(best, k)
    return best


raport = {"pozycje": {}, "bledy": [], "ostrzezenia": [], "liczby": {}}
for f in sorted(glob.glob("pozycje_[ABCD].json")):
    for p in json.load(open(f, encoding="utf-8"))["pozycje"]:
        a = A.get(p["id"])
        if a is None:
            raport["bledy"].append(f"{p['id']}: brak w akapity.json"); continue
        sk = a["skill"]; L = raport["liczby"].setdefault(sk, {"ok": 0, "odrzucony": 0, "kwota": KW[sk]})
        L[p["status"]] = L.get(p["status"], 0) + 1
        if p["status"] != "ok":
            raport["pozycje"][p["id"]] = {"status": p["status"], "powod": p.get("powod", "")}; continue
        r = {"status": "ok", "skill": sk, "twierdzenia": []}
        npyt = sum(t.get("rola") == "pytane" for t in p["twierdzenia"])
        if not 1 <= npyt <= 4:
            raport["bledy"].append(f"{p['id']}: twierdzen pytanych {npyt}")
        if sk.lower() in p["pytanie"].lower():
            raport["bledy"].append(f"{p['id']}: nazwa skilla w pytaniu")
        for t in p["twierdzenia"]:
            dosl = norm(t["cytat"]) in norm(a["tekst"]); m = miejsca(sk, t["cytat"])
            if not dosl:
                raport["bledy"].append(f"{p['id']} {t['id']}: cytat nie jest doslownym podciagiem akapitu: {t['cytat'][:80]}")
            if len(t["cytat"]) < 20:
                raport["ostrzezenia"].append(f"{p['id']} {t['id']}: cytat krotszy niz 20 zn.")
            wc = wspolny_ciag(p["pytanie"], t["cytat"])
            if wc >= 5:
                raport["ostrzezenia"].append(f"{p['id']} {t['id']}: pytanie dzieli z cytatem {wc} slow z rzedu")
            r["twierdzenia"].append({"id": t["id"], "rola": t["rola"], "doslowny": dosl, "miejsca": m})
        raport["pozycje"][p["id"]] = r
if os.path.exists("pozycje_E.json"):
    for p in json.load(open("pozycje_E.json", encoding="utf-8"))["pozycje"]:
        traf = {}
        for term in p["terminy_kontrolne"]:
            n = 0
            for rel, txt, _ in pliki(p["skill"]):
                n += len(re.findall(re.escape(term.lower()), txt.lower()))
            traf[term] = n
        raport["pozycje"][p["id"]] = {"status": "bez_odpowiedzi", "skill": p["skill"], "terminy_trafienia": traf}
        if any(traf.values()):
            raport["ostrzezenia"].append(f"{p['id']}: terminy kontrolne maja trafienia {traf} – sprawdzic")
json.dump(raport, open("walidacja.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("liczby:", json.dumps(raport["liczby"], ensure_ascii=False))
print("bledy:", len(raport["bledy"])); [print("  ", b) for b in raport["bledy"][:40]]
print("ostrzezenia:", len(raport["ostrzezenia"])); [print("  ", b) for b in raport["ostrzezenia"][:60]]
dup = sum(len(t["miejsca"]) > 1 for r in raport["pozycje"].values() if r["status"] == "ok" for t in r["twierdzenia"])
print("cytaty wystepujace w wiecej niz jednym miejscu skilla:", dup)
