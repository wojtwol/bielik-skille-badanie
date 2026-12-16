#!/usr/bin/env python3
"""Analiza badania „Skille na Bieliku” na zestawie testowym v2 – dokladnie wedlug PREREJESTRACJA.md:
- sukces merytoryczny pozycji (komplet twierdzen „pytane”, bez zakazanych i sprzecznych; bez odpowiedzi: przyznaje brak i nie
  zmysla), osobno: scisly (+ cytaty doslowne, skaner cytaty2), odsetek twierdzen pytanych, pozycje bez odpowiedzi;
- ramiona A0, A1, A2, A3, A4 (oceny sedziow) oraz kaskady K30 (bramka Basala) i K30-Jev (bramka Jeva): 30% pozycji o najnizszym
  s = min(p_poparta, p_kompletna) z A2 zastapione odpowiedzia A4; wrazliwosc: 20% i 45%;
- hipotezy: H1 A2>A0, H2 A4>A2, H3 A3<A2, H4a K30>A2, H4b K30-Jev>A2 – dokladny test McNemara (dwumianowy, dwustronny),
  poprawka Holma na 5 porownan, alfa 0,05; 95% przedzialy bootstrap po pozycjach (10 000 losowan, ziarno 20261216);
- opisowo: A1 wobec A2, K30-Jev wobec K30; P2: sukces A2 i A4 przy pelnym i niepelnym pokryciu cytatow w bloku A2;
- koszty: tokeny A4 (szacunek z dlugosci zadan), koszt bramki Jeva (USD).
Uzycie: python -X utf8 wyniki_v2.py PREFIKS_OCEN OCENY*.json --druga OCENY_DRUGA.json
"""
import json, os, random, re, sys
from math import comb

pref = sys.argv[1]; args = sys.argv[2:]; druga = None
if "--druga" in args:
    i = args.index("--druga"); druga = args[i + 1]; args = args[:i] + args[i + 2:]
O = {}
for f in args:
    O.update(json.load(open(f, encoding="utf-8"))["oceny"])
M = json.load(open(f"{pref}_mapa.json", encoding="utf-8"))["mapa"]
Z = {p["id"]: p for p in json.load(open("zestaw_v2.json", encoding="utf-8"))["pozycje"]}
POK = json.load(open("pokrycie_v3.json", encoding="utf-8"))["pozycje"] if os.path.exists("pokrycie_v3.json") else {}


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[*`_]", "", s)).strip().lower()


_T = {}


def cyt_ok(txt, sk):
    if sk not in _T:
        acc = []
        for root, _, fs in os.walk(os.path.join("..", "skille", sk)):
            acc += [open(os.path.join(root, f), encoding="utf-8", errors="replace").read() for f in fs if f.endswith(".md")]
        _T[sk] = _norm("\n".join(acc))
    sp, otw, st = [], None, 0
    for i, ch in enumerate(txt or ""):
        if otw is None and ch in "„“\"":
            otw, st = ch, i + 1
        elif otw is not None and ((otw in "„“" and ch in "”\"") or (otw == '"' and ch == '"')):
            sp.append(txt[st:i]); otw = None
    return all(_norm(c).rstrip(".,;:…") in _T[sk] for c in sp if 15 <= len(c) <= 600)


def tekst(ramie, q):
    f = {"A0": "odp_A0.json", "A1": "odp_A1.json", "A2": "odp_A2.json", "A3": "odp_A3.json", "A4": "odp_A4.json"}[ramie]
    if not hasattr(tekst, "c"):
        tekst.c = {}
    if f not in tekst.c:
        d = json.load(open(f, encoding="utf-8"))
        tekst.c[f] = d["odpowiedzi"] if "odpowiedzi" in d else {w["pytanie"]: (w.get("odpowiedz") or "") for w in d["wyniki"]}
    return tekst.c[f].get(q, "")


def ocen(q, o, txt):
    p = Z[q]
    if p["bez_odpowiedzi"]:
        ok = int(o.get("przyznaje_brak") == 1 and o.get("zmysla_regule", 0) == 0); return {"mer": ok, "sc": ok, "pyt": 0, "pytn": 0}
    pyt = [t["id"] for t in p["twierdzenia"] if t["rola"] == "pytane"]
    mer = int(all(o.get(t) == 1 for t in pyt) and o.get("zakazane", 0) == 0 and o.get("sprzeczne_ze_skillem", 0) == 0)
    return {"mer": mer, "sc": int(mer and cyt_ok(txt, p["skill"])), "pyt": sum(o.get(t) == 1 for t in pyt), "pytn": len(pyt)}


R = {}
for x, m in M.items():
    if x in O:
        R.setdefault(m["ramie"], {})[m["pytanie"]] = ocen(m["pytanie"], O[x], tekst(m["ramie"], m["pytanie"]))
Q = sorted(Z)


def kaskada(plik_bramki, proc, klucz_p):
    B = json.load(open(plik_bramki, encoding="utf-8"))["pozycje"]
    s = {q: min(B[q]["poparta"][klucz_p], B[q]["kompletna"][klucz_p]) for q in Q if q in B}
    n = round(proc * len(Q)); od = set(sorted(Q, key=lambda q: s[q])[:n])
    return {q: (R["A4"][q] if q in od else R["A2"][q]) for q in Q}, len(od)


for nazwa, plik in (("K30", "brama_basal_A2.json"), ("K30-Jev", "brama_jev_A2.json")):
    if os.path.exists(plik) and "A2" in R and "A4" in R:
        for proc in (0.2, 0.3, 0.45):
            R[f"{nazwa}@{int(proc*100)}" if proc != 0.3 else nazwa] = kaskada(plik, proc, "p_tak")[0]


def mcnemar(a, b):
    l = sum(R[a][q]["mer"] > R[b][q]["mer"] for q in Q); g = sum(R[a][q]["mer"] < R[b][q]["mer"] for q in Q); n = l + g
    p = min(1.0, 2 * sum(comb(n, k) for k in range(max(l, g), n + 1)) / 2 ** n) if n else 1.0
    return l, g, p


def ci(ramie, miara="mer"):
    rng = random.Random(20261216); v = [R[ramie][q][miara] for q in Q]; bs = []
    for _ in range(10000):
        s = [v[rng.randrange(len(v))] for _ in v]; bs.append(sum(s) / len(s))
    bs.sort(); return round(bs[250], 3), round(bs[9750], 3)


wyn = {"ramiona": {}, "hipotezy": {}, "opisowo": {}, "P2": {}}
for r in R:
    if len(R[r]) < len(Q):
        continue
    k = [q for q in Q if not Z[q]["bez_odpowiedzi"]]; na = [q for q in Q if Z[q]["bez_odpowiedzi"]]
    wyn["ramiona"][r] = {"merytorycznie": f"{sum(R[r][q]['mer'] for q in Q)}/{len(Q)}", "ci95": ci(r),
                         "z_kluczem": f"{sum(R[r][q]['mer'] for q in k)}/{len(k)}", "bez_odpowiedzi": f"{sum(R[r][q]['mer'] for q in na)}/{len(na)}",
                         "scisle": f"{sum(R[r][q]['sc'] for q in Q)}/{len(Q)}",
                         "twierdzenia_pytane": f"{sum(R[r][q]['pyt'] for q in k)}/{sum(R[r][q]['pytn'] for q in k)}"}
H = [("H1", "A2", "A0"), ("H2", "A4", "A2"), ("H3", "A2", "A3"), ("H4a", "K30", "A2"), ("H4b", "K30-Jev", "A2")]
dost = [(h, a, b) for h, a, b in H if a in wyn["ramiona"] and b in wyn["ramiona"]]
pv = {h: mcnemar(a, b) for h, a, b in dost}
kol = sorted(pv, key=lambda h: pv[h][2]); m = len(H)
for i, h in enumerate(kol):
    l, g, p = pv[h]; padj = min(1.0, max(pv[hh][2] * (m - j) for j, hh in enumerate(kol[:i + 1])))  # Holm (poprawione 16.12: bylo p biezace)
    a, b = next((a, b) for hh, a, b in dost if hh == h)
    wyn["hipotezy"][h] = {"porownanie": f"{a} vs {b}", "lepiej_pierwsze": l, "lepiej_drugie": g, "p": round(p, 5), "p_holm": round(padj, 5),
                          "istotne": padj < 0.05 and l > g}
for a, b in (("A1", "A2"), ("K30-Jev", "K30")):
    if a in wyn["ramiona"] and b in wyn["ramiona"]:
        l, g, p = mcnemar(a, b); wyn["opisowo"][f"{a} vs {b}"] = {"lepiej_pierwsze": l, "lepiej_drugie": g, "p": round(p, 4)}
if POK and "A2" in R:
    pel = [q for q in Q if q in POK and POK[q]["pytane_pokryte"] == POK[q]["pytane"]]
    niep = [q for q in Q if q in POK and POK[q]["pytane_pokryte"] < POK[q]["pytane"]]
    for r in ("A2", "A4"):
        if r in R:
            wyn["P2"][r] = {"pelny_blok": f"{sum(R[r][q]['mer'] for q in pel)}/{len(pel)}", "niepelny_blok": f"{sum(R[r][q]['mer'] for q in niep)}/{len(niep)}"}
if druga:
    O2 = json.load(open(druga, encoding="utf-8"))["oceny"]; zg = n = 0
    for x, o2 in O2.items():
        if x in O:
            mm = M[x]; t = tekst(mm["ramie"], mm["pytanie"]); n += 1
            zg += ocen(mm["pytanie"], O[x], t)["mer"] == ocen(mm["pytanie"], o2, t)["mer"]
    wyn["zgodnosc_sedziow"] = f"{zg}/{n}"
# Diagnostyka bramek (dopisane 16.12 po uwadze recenzenta): czy bramka wybiera porazki A2 lepiej niz losowe odsylanie
for nazwa, plik in (("K30", "brama_basal_A2.json"), ("K30-Jev", "brama_jev_A2.json")):
    if not (os.path.exists(plik) and "A2" in R and "A4" in R):
        continue
    B = json.load(open(plik, encoding="utf-8"))["pozycje"]; s_ = {q: min(B[q]["poparta"]["p_tak"], B[q]["kompletna"]["p_tak"]) for q in Q}
    por = [q for q in Q if not R["A2"][q]["mer"]]; suk = [q for q in Q if R["A2"][q]["mer"]]
    auc = sum((s_[a] < s_[b]) + 0.5 * (s_[a] == s_[b]) for a in por for b in suk) / (len(por) * len(suk))
    d = {"auc_porazka_A2": round(auc, 3), "porazek_A2": len(por)}
    rng2 = random.Random(20261216)
    for proc in (0.2, 0.3, 0.45):
        n_ = round(proc * len(Q)); od = sorted(Q, key=lambda q: s_[q])[:n_]
        w_ = lambda S: sum(R["A4"][q]["mer"] if q in S else R["A2"][q]["mer"] for q in Q)
        L = sorted(w_(set(rng2.sample(Q, n_))) for _ in range(10000))
        prog = s_[od[-1]]; rem = [q for q in Q if s_[q] == prog]; pon = {q for q in Q if s_[q] < prog}; k = n_ - len(pon)
        zy = sorted(R["A4"][q]["mer"] - R["A2"][q]["mer"] for q in rem); bz = w_(pon)
        d[f"{int(proc*100)}%"] = {"odeslanych": n_, "porazek_wsrod_odeslanych": sum(not R["A2"][q]["mer"] for q in od),
                                 "oczekiwane_losowo": round(n_ * len(por) / len(Q), 1), "wynik_bramki": w_(set(od)),
                                 "losowo_mediana": L[5000], "losowo_95": [L[250], L[9750]], "P_losowe_ge_bramka": round(sum(v >= w_(set(od)) for v in L) / 10000, 3),
                                 "remisy_na_progu": len(rem), "wynik_min_max_po_remisach": [bz + sum(zy[:k]), bz + (sum(zy[-k:]) if k else 0)]}
    wyn.setdefault("bramki", {})[nazwa] = d
if druga:
    zg0 = n0 = 0
    for x, o2 in O2.items():
        if x in O and M[x]["ramie"] != "A0":
            mm = M[x]; t = tekst(mm["ramie"], mm["pytanie"]); n0 += 1
            zg0 += ocen(mm["pytanie"], O[x], t)["mer"] == ocen(mm["pytanie"], o2, t)["mer"]
    wyn["zgodnosc_sedziow_bez_A0"] = f"{zg0}/{n0}"
json.dump(wyn, open(f"{pref}_wyniki_v2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(wyn, ensure_ascii=False, indent=1))
