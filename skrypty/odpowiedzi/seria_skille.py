#!/usr/bin/env python3
"""Seria pomiaru czytania skilli przez Bielika v3.2 FP8 w vLLM (15.12.2026), bez platnych modeli.
2 warianty x 6 pytan x 3 przebiegi (temperatura 0,3, ziarna 1–3), 3 watki.
 A: reasoning_effort=medium, instrukcja agenta, bez ponaglen.
 B: reasoning_effort=none, instrukcja agenta, ponaglenie (najwyzej 2), gdy model konczy, zanim cokolwiek przeczytal (czytaj).
Narzedzia tylko do odczytu: lista_skilli, szukaj (v2: SKILL.md najpierw, CHANGELOG na koncu, <=8/plik, 25 lacznie),
czytaj (v3: cale wiersze do 6000 zn., prawdziwy koniec zakresu). Zapis: kazde wywolanie z zakresem/trafieniami,
'dotarl' = model dostal wiersz zrodlowy z klucza; kontrola cytatow w plikach skilla.
Uzycie: seria_skille.py KATALOG_SKILLI klucz_skille.json WYNIK.json
"""
import concurrent.futures as cf, json, os, re, sys, time, urllib.request, urllib.error

URL = "http://127.0.0.1:8012/v1/chat/completions"
SK, KLUCZ, OUT = os.path.expanduser(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
MAX_ZN = 6000
ALERT = os.path.expanduser("~/bielik32/ALERT")


def _plik(skill, sciezka):
    p = os.path.realpath(os.path.join(SK, skill, sciezka))
    if not p.startswith(os.path.realpath(SK) + os.sep) or not os.path.isfile(p):
        raise ValueError(f"brak pliku {skill}/{sciezka}")
    return p


def lista_skilli():
    out = []
    for s in sorted(os.listdir(SK)):
        f = os.path.join(SK, s, "SKILL.md")
        if os.path.isfile(f):
            m = re.search(r"^description:\s*(.+?)$", open(f, encoding="utf-8").read(4000), re.M)
            out.append({"skill": s, "opis": (m.group(1) if m else "")[:600]})
    return out


def szukaj(skill, fraza):
    base = os.path.join(SK, skill)
    pliki = []
    for root, _, files in os.walk(base):
        for fn in files:
            if fn.endswith((".md", ".txt")):
                rel = os.path.relpath(os.path.join(root, fn), base)
                pliki.append((0 if rel == "SKILL.md" else 2 if fn.upper().startswith("CHANGELOG") else 1, rel))
    hits = []
    for _, rel in sorted(pliki):
        n = 0
        for i, line in enumerate(open(os.path.join(base, rel), encoding="utf-8", errors="replace"), 1):
            if fraza.lower() in line.lower():
                hits.append({"plik": rel, "wiersz": i, "tekst": line.strip()[:200]}); n += 1
                if n >= 8:
                    break
        if len(hits) >= 25:
            break
    return hits[:25]


def czytaj(skill, sciezka="SKILL.md", od=1, do=80):
    lines = open(_plik(skill, sciezka), encoding="utf-8").read().splitlines()
    od, do = max(1, int(od)), min(len(lines), int(do), int(od) + 150)
    out, zn, ost = [], 0, od - 1
    for i in range(od, do + 1):
        w = f"{i}: {lines[i-1]}"
        if out and zn + len(w) > MAX_ZN:
            break
        out.append(w[:MAX_ZN]); zn += len(w); ost = i
    return {"plik": sciezka, "wierszy_w_pliku": len(lines), "od": od, "do": ost,
            "uwaga": f"zwrócono wiersze {od}–{ost}; dalszy ciąg: czytaj od {ost + 1}" if ost < do else "", "tekst": "\n".join(out)}


NARZ = {"lista_skilli": lista_skilli, "szukaj": szukaj, "czytaj": czytaj}
DEF = [
    {"type": "function", "function": {"name": "lista_skilli", "description": "Lista dostępnych skilli (folderów z instrukcjami) z opisami.",
     "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "szukaj", "description": "Szuka frazy w plikach .md skilla; zwraca plik, numer wiersza i wiersz.",
     "parameters": {"type": "object", "properties": {"skill": {"type": "string"}, "fraza": {"type": "string"}}, "required": ["skill", "fraza"]}}},
    {"type": "function", "function": {"name": "czytaj", "description": "Czyta wiersze od–do (najwyżej 150, w granicy ok. 6000 znaków) z pliku skilla, domyślnie SKILL.md; podaje, do którego wiersza faktycznie zwrócił.",
     "parameters": {"type": "object", "properties": {"skill": {"type": "string"}, "sciezka": {"type": "string"},
                    "od": {"type": "integer"}, "do": {"type": "integer"}}, "required": ["skill"]}}},
]
SYS = ("Działasz samodzielnie jako agent i nie kończysz, dopóki nie znajdziesz odpowiedzi w plikach skilla. Skille są po "
       "angielsku albo po polsku – szukaj w języku skilla, także symboli. Gdy wyszukiwanie nic nie da, zmień frazę albo czytaj "
       "pliki kolejnymi fragmentami. Pracujesz jako asystent prawnika; odpowiadasz wyłącznie na podstawie przeczytanej treści "
       "skilla i wskazujesz plik oraz wiersze.")
PONAGLENIE = "Kontynuuj samodzielnie: użyj narzędzi i przeczytaj odpowiedni fragment skilla, a odpowiedź podaj dopiero potem."


def post(body):
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))


def przebieg(wariant, qid, seed):
    q = KLUCZ["pytania"][qid]
    effort = "medium" if wariant == "A" else "none"
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": q["pytanie"]}]
    log = {"wariant": wariant, "pytanie": qid, "seed": seed, "kroki": [], "ponaglenia": 0, "dostal": []}
    czytal = False
    t0 = time.time()
    for krok in range(16):
        if os.path.exists(ALERT):
            log["stop"] = "ALERT"; break
        body = {"model": "bielik-v3.2-fp8", "messages": msgs, "tools": DEF, "tool_choice": "auto", "temperature": 0.3,
                "seed": seed, "max_tokens": 2000 if effort != "none" else 1200, "chat_template_kwargs": {"reasoning_effort": effort}}
        try:
            r = post(body)
        except urllib.error.HTTPError as e:
            log["blad_http"] = {"kod": e.code, "tresc": e.read().decode("utf-8", "replace")[:600]}; break
        m = r["choices"][0]["message"]
        tc = m.get("tool_calls") or []
        log["kroki"].append({"krok": krok, "prompt_tokens": r["usage"]["prompt_tokens"],
                             "wywolania": [(t["function"]["name"], t["function"]["arguments"]) for t in tc]})
        if not tc:
            if wariant == "B" and not czytal and log["ponaglenia"] < 2:
                log["ponaglenia"] += 1
                msgs += [{"role": "assistant", "content": m.get("content") or ""}, {"role": "user", "content": PONAGLENIE}]
                continue
            log["odpowiedz"] = m.get("content") or ""; break
        msgs.append({"role": "assistant", "content": m.get("content"), "tool_calls": tc})
        for t in tc:
            name = t["function"]["name"]
            try:
                args = json.loads(t["function"]["arguments"] or "{}")
                wynik = NARZ[name](**args)
            except Exception as e:
                wynik, args = {"blad": repr(e)[:300]}, {}
            if name == "czytaj" and "od" in wynik:
                czytal = True
                log["dostal"].append({"rodzaj": "czytaj", "skill": args.get("skill"), "plik": wynik["plik"], "od": wynik["od"], "do": wynik["do"]})
            if name == "szukaj" and isinstance(wynik, list):
                log["dostal"] += [{"rodzaj": "szukaj", "skill": args.get("skill"), "plik": h["plik"], "od": h["wiersz"], "do": h["wiersz"]} for h in wynik]
            msgs.append({"role": "tool", "tool_call_id": t["id"], "content": json.dumps(wynik, ensure_ascii=False)[:MAX_ZN + 600]})
    log["czas_s"] = round(time.time() - t0, 1)
    z = q["zrodlo"]
    trafia = lambda d: d["skill"] == z["skill"] and d["plik"] == z["plik"] and any(d["od"] <= w <= d["do"] for w in z["wiersze"])
    # 'przeczytal' = dostal pelne wiersze zrodlowe przez czytaj; 'trafienie' = tylko 200 zn. wiersza z wyszukiwania
    log["przeczytal"] = any(trafia(d) for d in log["dostal"] if d["rodzaj"] == "czytaj")
    log["trafienie"] = any(trafia(d) for d in log["dostal"] if d["rodzaj"] == "szukaj")
    log["cytaty"] = sprawdz_cytaty(log.get("odpowiedz", ""), z["skill"])
    return log


_TEKSTY = {}


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[*`_]", "", s)).strip().lower()


def sprawdz_cytaty(txt, skill):
    if skill not in _TEKSTY:
        acc = []
        for root, _, files in os.walk(os.path.join(SK, skill)):
            for fn in files:
                if fn.endswith((".md", ".txt", ".py")):
                    acc.append(open(os.path.join(root, fn), encoding="utf-8", errors="replace").read())
        _TEKSTY[skill] = _norm("\n".join(acc))
    cyt = re.findall(r"[„\"“]([^„\"“”]{15,300})[\"”]", txt or "")
    return [{"cytat": c[:160], "jest_w_skillu": _norm(c).rstrip(".,;:…") in _TEKSTY[skill]} for c in cyt]


if __name__ == "__main__":
    zad = [(w, q, s) for w in ("A", "B") for q in KLUCZ["pytania"] for s in (1, 2, 3)]
    wyniki = []
    t0 = time.time()
    with cf.ThreadPoolExecutor(1) as ex:
        fut = {ex.submit(przebieg, *z): z for z in zad}
        for f in cf.as_completed(fut):
            try:
                l = f.result()
            except Exception as e:
                l = {"wariant": fut[f][0], "pytanie": fut[f][1], "seed": fut[f][2], "wyjatek": repr(e)[:400]}
            wyniki.append(l)
            print(time.strftime("%T"), l.get("wariant"), l.get("pytanie"), l.get("seed"), "| krokow", len(l.get("kroki", [])),
                  "| przeczytal", l.get("przeczytal"), "| trafienie", l.get("trafienie"), "| pon.", l.get("ponaglenia"), "| blad", (l.get("blad_http") or {}).get("kod"),
                  l.get("wyjatek", ""), flush=True)
            json.dump({"czas_s": round(time.time() - t0, 1), "wyniki": wyniki}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
