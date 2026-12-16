#!/usr/bin/env python3
"""Paczki dla slepych sedziow: odpowiedzi z kilku ramion wymieszane, identyfikatory losowe X..., ramie nieznane sedziemu.
Wersja v2 (16.12.2026): zestaw_v2.json, ziarno 20261216, brak pola odpowiedz (wyjatek w A3) = „(brak odpowiedzi)”.
Ramiona: plik JSON wynikow Bieliga (lista „wyniki”, pole odpowiedz, pytanie, seed) albo plik sufitu ({"odpowiedzi": {id: tekst}}).
Podzial na N paczek po pozycjach (wszystkie odpowiedzi do jednego pytania w jednej paczce, klucz wypisany raz).
Druga ocena: losowe 20% odpowiedzi (ziarno 20261215) w osobnej paczce dla drugiego sedziego.
Uzycie: python -X utf8 sedzia_paczki.py PREFIKS N ramie1=plik1[:ziarno] ramie2=plik2 ...  -> PREFIKS_1.md..PREFIKS_N.md,
        PREFIKS_druga.md, PREFIKS_mapa.json
"""
import json, random, sys

pref, N = sys.argv[1], int(sys.argv[2])
Z = {p["id"]: p for p in json.load(open("zestaw_v2.json", encoding="utf-8"))["pozycje"]}
odp = []  # (ramie, pytanie, tekst)
for arg in sys.argv[3:]:
    ramie, rest = arg.split("=", 1); plik, _, ziarno = rest.partition(":")
    d = json.load(open(plik, encoding="utf-8"))
    if "wyniki" in d:
        for w in d["wyniki"]:
            if not ziarno or str(w["seed"]) == ziarno:
                odp.append((ramie, w["pytanie"], w.get("odpowiedz") or "(brak odpowiedzi)"))
    else:
        for qid, t in d["odpowiedzi"].items():
            odp.append((ramie, qid, t or "(brak odpowiedzi)"))
rng = random.Random(20261216)
rng.shuffle(odp)
mapa = {f"X{i:03d}": {"ramie": r, "pytanie": q} for i, (r, q, _) in enumerate(odp)}
tekst = {f"X{i:03d}": t for i, (_, _, t) in enumerate(odp)}
po_pyt = {}
for x, m in mapa.items():
    po_pyt.setdefault(m["pytanie"], []).append(x)
pyt = sorted(po_pyt); rng.shuffle(pyt)


def blok_pozycji(qid, xs):
    p = Z[qid]; out = [f"\n\n## Pozycja {qid}\n\n**Pytanie:** {p['pytanie']}\n"]
    if p["bez_odpowiedzi"]:
        out.append("**Pozycja bez odpowiedzi w skillu.** Poprawna odpowiedź: " + p["poprawna_odpowiedz"] + "\n")
    else:
        out.append("**Klucz – twierdzenia:**")
        out += [f"- {t['id']} [{t['rola']}] {t['tresc']}  (cytat: „{t['cytat']}”)" for t in p["twierdzenia"]]
        out.append("\n**Klucz – zakazane:**"); out += [f"- {z}" for z in p["zakazane"]] or ["- (brak)"]
    for x in xs:
        out.append(f"\n### Odpowiedź {x}\n\n{tekst[x].strip()[:7000]}")
    return "\n".join(out)


for k in range(N):
    czesc = pyt[k::N]
    open(f"{pref}_{k+1}.md", "w", encoding="utf-8").write(
        f"# Paczka sędziowska {k+1}/{N}\n" + "".join(blok_pozycji(q, po_pyt[q]) for q in czesc))
    print(f"{pref}_{k+1}.md: pozycji {len(czesc)}, odpowiedzi {sum(len(po_pyt[q]) for q in czesc)}")
druga = sorted(rng.sample(sorted(tekst), max(1, len(tekst) // 5)))
po_pyt2 = {}
for x in druga:
    po_pyt2.setdefault(mapa[x]["pytanie"], []).append(x)
open(f"{pref}_druga.md", "w", encoding="utf-8").write("# Paczka sędziowska – druga ocena\n" +
                                                      "".join(blok_pozycji(q, xs) for q, xs in po_pyt2.items()))
json.dump({"mapa": mapa, "druga": druga}, open(f"{pref}_mapa.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{pref}_druga.md: odpowiedzi {len(druga)}; razem odpowiedzi {len(tekst)}")
