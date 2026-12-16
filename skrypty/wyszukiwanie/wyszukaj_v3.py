#!/usr/bin/env python3
"""Wyszukiwanie v3 (krok 1 „darmowe poprawki”, WW 15.12: „Tak, zaczynaj od kroku 1”). Decyzje zapisane przed pomiarem:
- jednostka = akapit (wiersze lamane twardo scalone; element listy zaczyna nowy akapit); akapit > 700 zn. dzielony na
  kawalki <= 700 zn. na granicach zdan, z numerami wierszy kawalka;
- bloki ``` sledzone: wiersz kodu nie jest trafieniem ani naglowkiem; blok kodu dolaczany jako kontekst (<= 400 zn.) do
  akapitu, ktory go poprzedza;
- tabela: kazdy wiersz danych = jednostka, z wierszem naglowka tabeli jako kontekstem (wiersze separatora pomijane);
- naglowki (#) tylko jako sciezka sekcji (kontekst), nie trafienia;
- wylaczone: CHANGELOG*, sciezki z /fixtures/, /evals/, /tests/; woloszyk-method/corrections/log.md zostaje, oznaczony
  w bloku jako „dziennik korekt” (sciezka sekcji niesie date wpisu);
- duplikaty: identyczny tekst jednostki (po normalizacji) w kilku miejscach -> jedna jednostka z lista miejsc;
- zapytanie = tresc pytania z prefiksem trybu „retrieval” EuroDense (jak v2); kodowanie: sciezka sekcji + tekst jednostki;
- wybor: ranking gesty, do 16 jednostek, budzet bloku 11 000 zn., bez ucinania (CAP 1800 > najdluzsza jednostka 1676 zn.);
  POPRAWKA PO POMIARZE NA ROBOCZYCH (15.12 ok. 18:45): pierwsza wersja (limit 3 jednostek z pliku, do 10 jednostek, CAP 1500)
  dala 75/101 pytanych na roboczych wobec 85/101 w v2 – limit na plik odcinal skille z jednym plikiem (completeness-gate),
  bloki wyszly o polowe krotsze (mediana 5,6 tys. zn. wobec 9,5 tys.). Zmiana oparta wylacznie na czesci roboczej;
- kontekst trafienia bedacego elementem listy: najblizszy poprzedzajacy akapit nie-listowy tej samej sekcji (<= 15 wierszy
  wyzej), do 400 zn., jako „wprowadzenie”;
- kolejnosc w bloku: od najslabszego do najlepszego trafienia (najlepszy najblizej pytania); kazdy fragment ma jedno
  oznaczenie [Fn] z plikiem i zakresem wierszy.
Uzycie: ~/poldense/.venv/bin/python wyszukaj_v3.py KATALOG_SKILLI WYNIK.json KLUCZ_V2FORMAT.json
"""
import importlib.util, json, os, re, sys, time
import numpy as np

SK, OUT, KL = os.path.expanduser(sys.argv[1]), sys.argv[2], json.load(open(sys.argv[3], encoding="utf-8"))["pytania"]
K, NA_PLIK, BUDZET, KAWAL, CAP = 16, 99, 11000, 700, 1800
LISTA = re.compile(r"^\s*([-*+]|\d+[.)])\s+")
sp = importlib.util.spec_from_file_location("eurodense_index", os.path.expanduser("~/enes/eurodense_index.py"))
edi = importlib.util.module_from_spec(sp); sys.modules["eurodense_index"] = edi; sp.loader.exec_module(edi)
edi.enforce_offline()
QP, DP = edi.MODES["retrieval"]
enc = edi.STEncoder(os.path.expanduser("~/models/eurodense-435m"), max_tokens=512, batch_size=32, device="cuda", fp16=True)


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def kawalki(tekst, wiersze):
    """Podzial dlugiego akapitu na zdania; wiersze = lista numerow wiersza dla kazdego znaku tekstu."""
    if len(tekst) <= KAWAL:
        return [(tekst, wiersze[0], wiersze[-1])]
    out, start = [], 0
    granice = [m.end() for m in re.finditer(r"(?<=[.;:!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ„“\"(`*\[0-9-])", tekst)] + [len(tekst)]
    kon = 0
    for g in granice:
        if g - start > KAWAL and kon > start:
            out.append((tekst[start:kon].strip(), wiersze[start], wiersze[kon - 1])); start = kon
        kon = g
    out.append((tekst[start:].strip(), wiersze[start], wiersze[-1]))
    return [o for o in out if o[0]]


def jednostki(skill):
    base = os.path.join(SK, skill); J = []
    for root, _, files in os.walk(base):
        for fn in sorted(files):
            rel = os.path.relpath(os.path.join(root, fn), base).replace("\\", "/")
            if not fn.endswith(".md") or fn.upper().startswith("CHANGELOG") or any(x in "/" + rel for x in ("/fixtures/", "/evals/", "/tests/")):
                continue
            L = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read().split("\n")
            dziennik = rel == "corrections/log.md"
            sekcja, kod, kodbuf, cur, tab_nagl = {}, False, [], None, None
            akapity = []  # (tekst, wiersze_znakow, lista?, sekcja, od)

            def zamknij():
                nonlocal cur
                if cur and len(cur["t"]) >= 30:
                    akapity.append(cur)
                cur = None
            for i, line in enumerate(L, 1):
                s = line.rstrip()
                if s.lstrip().startswith("```"):
                    if kod:  # koniec bloku -> kontekst ostatniego akapitu
                        if akapity and not akapity[-1].get("kod"):
                            akapity[-1]["kod"] = norm(" ".join(kodbuf))[:400]
                        kodbuf = []
                    else:
                        zamknij()
                    kod = not kod; continue
                if kod:
                    kodbuf.append(s); continue
                st = s.strip()
                if not st:
                    zamknij(); tab_nagl = None if not st.startswith("|") else tab_nagl; continue
                if re.match(r"#{1,6} ", st):
                    zamknij(); n = len(st) - len(st.lstrip("#"))
                    sekcja = {k: v for k, v in sekcja.items() if k < n}; sekcja[n] = st.strip("# ").strip(); tab_nagl = None; continue
                sciezka = " > ".join(sekcja[k] for k in sorted(sekcja))
                if st.startswith("|"):
                    zamknij()
                    if re.fullmatch(r"\|[\s:|-]+\|?", st):
                        continue
                    if tab_nagl is None:
                        tab_nagl = st; continue
                    akapity.append({"t": st, "w": [i] * len(st), "lista": False, "sek": sciezka, "od": i, "tab": tab_nagl}); continue
                tab_nagl = None
                if LISTA.match(s) or cur is None:
                    zamknij(); cur = {"t": st, "w": [i] * len(st), "lista": bool(LISTA.match(s)), "sek": sciezka, "od": i}
                else:
                    cur["t"] += " " + st; cur["w"] += [i] * (len(st) + 1)
            zamknij()
            for k, a in enumerate(akapity):
                wpr = None
                if a["lista"]:
                    for b in reversed(akapity[:k]):
                        if b["sek"] != a["sek"] or a["od"] - b["w"][-1] > 15:
                            break
                        if not b["lista"] and not b.get("tab"):
                            wpr = (b["t"][:400], b["od"]); break
                for t, od, do in kawalki(a["t"], a["w"]):
                    J.append({"plik": rel, "od": od, "do": do, "sek": a["sek"], "tekst": t, "tab": a.get("tab"),
                              "kod": a.get("kod") if do == a["w"][-1] else None, "wpr": wpr, "dziennik": dziennik})
    # duplikaty
    uniq, idx = [], {}
    for j in J:
        k = norm(j["tekst"]).lower()
        if k in idx:
            uniq[idx[k]].setdefault("inne_miejsca", []).append(f"{j['plik']}:{j['od']}")
        else:
            idx[k] = len(uniq); uniq.append(j)
    return uniq


def fragment(n, j):
    zakres = f"w. {j['od']}" if j["od"] == j["do"] else f"w. {j['od']}–{j['do']}"
    gl = f"[F{n}] plik {j['plik']}, {zakres}" + (f" (sekcja: {j['sek']})" if j["sek"] else "") + \
         (" – dziennik korekt" if j["dziennik"] else "") + (f"; ta sama treść także: {', '.join(j['inne_miejsca'][:3])}" if j.get("inne_miejsca") else "") + ":"
    czesci = [gl]
    if j["wpr"]:
        czesci.append(f"(wprowadzenie, w. {j['wpr'][1]}: {j['wpr'][0]})")
    if j["tab"]:
        czesci.append(f"(nagłówek tabeli: {j['tab'][:300]})")
    t = j["tekst"] if len(j["tekst"]) <= CAP else j["tekst"][:CAP].rstrip() + " […]"
    czesci.append(t)
    if j["kod"]:
        czesci.append(f"(kod pod akapitem: {j['kod']})")
    return "\n".join(czesci)


t0 = time.time(); wyn = {"decyzje": __doc__.split("Uzycie:")[0].strip(), "pytania": {}}; cache = {}
for qid, q in KL.items():
    sk = q["zrodlo"]["skill"]
    if sk not in cache:
        J = jednostki(sk)
        E = edi.l2_normalise(enc.encode([DP + (j["sek"] + "\n" if j["sek"] else "") + (j["tab"] + "\n" if j["tab"] else "") + j["tekst"] for j in J]))
        cache[sk] = (J, E); print(sk, len(J), "jednostek", round(time.time() - t0, 1), "s", flush=True)
    J, E = cache[sk]
    qe = edi.l2_normalise(enc.encode([QP + q["pytanie"]]))[0]; sc = E @ qe
    wyb, ile = [], {}
    for i in np.argsort(-sc):
        if ile.get(J[i]["plik"], 0) >= NA_PLIK:
            continue
        wyb.append(i); ile[J[i]["plik"]] = ile.get(J[i]["plik"], 0) + 1
        if len(wyb) >= K:
            break
    frag, dl = [], 0
    for i in wyb:  # od najlepszego, z budzetem
        f = fragment(0, J[i])
        if dl + len(f) + 2 > BUDZET:
            continue
        frag.append(i); dl += len(f) + 2
    kolej = list(reversed(frag))  # najlepszy na koncu
    blok = "\n\n".join(fragment(n + 1, J[i]) for n, i in enumerate(kolej))
    wyn["pytania"][qid] = {"konf": {"v3": {"blok": blok, "zn_bloku": len(blok),
                           "trafienia": [{"plik": J[i]["plik"], "od": J[i]["od"], "do": J[i]["do"], "score": round(float(sc[i]), 4)} for i in frag]}}}
wyn["czas_s"] = round(time.time() - t0, 1)
json.dump(wyn, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("zapisano", OUT, wyn["czas_s"], "s")
