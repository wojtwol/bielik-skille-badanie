#!/usr/bin/env python3
"""Zestaw pomiarowy v1 – punkt odniesienia: v2 BEZ ZMIAN (blok konfiguracji E z wyszukaj_v2.py, to samo polecenie systemowe,
model <UŻYTKOWNIK>/bielik-11b-v3.2-instruct:Q6_K, temperatura 0,3, num_ctx 12288, num_predict 1500), tylko wariant think=false
(medium nie roznil sie od none: 24/30 vs 25/30, a kosztuje 3–5x czasu). Ziarna z argumentu: najpierw 1 (wynik glowny) dla
wszystkich pytan, potem 2,3 (tylko sygnal rozbieznosci dla licznika kaskady). Zapisywane sygnaly bramki: done_reason,
prompt_eval_count, ryzyko_uciecia, cytaty (stara kontrola v2) i cytaty2 (parowanie cudzyslowow skanerem – bez artefaktu
„tekst miedzy dwoma cytatami”). Bramka pamieci: MemFree >= 16 GiB, SwapFree >= 4,5 GiB.
Uzycie: odpowiedz_zestaw.py wyszukiwanie.json KATALOG_SKILLI WYNIK.json ZIARNA(np. 1 albo 2,3) KLUCZ_V2FORMAT.json
"""
import json, os, re, sys, time, urllib.request, urllib.error

WY, SK, OUT = json.load(open(sys.argv[1], encoding="utf-8")), os.path.expanduser(sys.argv[2]), sys.argv[3]
ZIARNA = [int(x) for x in sys.argv[4].split(",")]
PYT = {}
for p in sys.argv[5:]:
    PYT.update(json.load(open(p, encoding="utf-8"))["pytania"])
NCTX, KONF = 12288, WY["koncowa"]
URL = "http://127.0.0.1:11434"
MODEL = "<UŻYTKOWNIK>/bielik-11b-v3.2-instruct:Q6_K"
ALERT = os.path.expanduser("~/bielik32/ALERT")
SYS = ("Jesteś asystentem prawnika. Odpowiadasz wyłącznie na podstawie podanych fragmentów skilla (instrukcji metodycznej). "
       "Przy każdym twierdzeniu wskaż plik i wiersz fragmentu. Cytaty podawaj dosłownie, w języku fragmentu. "
       "Jeśli fragmenty nie wystarczają do odpowiedzi, napisz to wprost i nie uzupełniaj z własnej wiedzy.")


def post(path, body, timeout=900):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


_T = {}


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[*`_]", "", s)).strip().lower()


def cytaty(txt, skill):
    if skill not in _T:
        acc = []
        for root, _, files in os.walk(os.path.join(SK, skill)):
            for fn in files:
                if fn.endswith((".md", ".txt", ".py")):
                    acc.append(open(os.path.join(root, fn), encoding="utf-8", errors="replace").read())
        _T[skill] = _norm("\n".join(acc))
    return [{"cytat": c[:160], "jest_w_skillu": _norm(c).rstrip(".,;:…") in _T[skill]}
            for c in re.findall(r"[„\"“]([^„\"“”]{15,300})[\"”]", txt or "")]


mi = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
zaladowany = any(m["name"] == MODEL for m in json.load(urllib.request.urlopen(URL + "/api/ps"))["models"])
if (not zaladowany and mi["MemFree"] < 16 * 1048576) or mi["SwapFree"] < int(4.5 * 1048576):
    raise SystemExit(f"STOP: bramka pamieci MemFree={mi['MemFree']} SwapFree={mi['SwapFree']} kB")
def cytaty2(txt, skill):
    """Skaner: cudzyslowy parowane po kolei („…”, “…”, "…"); krotkie (< 15 zn.) konsumuja pare, ale nie sa sprawdzane."""
    cytaty(".", skill)  # zaladowanie tekstu skilla do _T
    spany, otw, start = [], None, 0
    for i, ch in enumerate(txt or ""):
        if otw is None and ch in "„“\"":
            otw, start = ch, i + 1
        elif otw is not None and ((otw in "„“" and ch in "”\"") or (otw == '"' and ch == '"')):
            spany.append(txt[start:i]); otw = None
    return [{"cytat": c[:160], "jest_w_skillu": _norm(c).rstrip(".,;:…") in _T[skill]} for c in spany if 15 <= len(c) <= 600]


obce = [m["name"] for m in json.load(urllib.request.urlopen(URL + "/api/ps"))["models"] if "bielik" not in m["name"].lower()]
if obce:
    raise SystemExit(f"STOP: cudzy model w Ollamie {obce}")
wyniki = []
try:
    for qid, q in PYT.items():
        skill = q["zrodlo"]["skill"]
        blok = WY["pytania"][qid]["konf"][KONF]["blok"]
        user = f"Fragmenty skilla {skill} (przed każdym wierszem jego numer):\n\n{blok}\n\nPytanie: {q['pytanie']}"
        for war, think, npred in (("none", False, 1500),):
            for seed in ZIARNA:
                if os.path.exists(ALERT):
                    raise SystemExit("STOP: ALERT")
                t = time.time()
                r = post("/api/chat", {"model": MODEL, "stream": False, "think": think, "keep_alive": "10m",
                                       "messages": [{"role": "system", "content": SYS}, {"role": "user", "content": user}],
                                       "options": {"temperature": 0.3, "seed": seed, "num_ctx": NCTX, "num_predict": npred}})
                m = r.get("message", {}); odp = m.get("content") or ""
                wyniki.append({"pytanie": qid, "wariant": war, "seed": seed, "odpowiedz": odp, "thinking_zn": len(m.get("thinking") or ""),
                               "done_reason": r.get("done_reason"), "prompt_eval_count": r.get("prompt_eval_count"),
                               "eval_count": r.get("eval_count"),
                               "ryzyko_uciecia": (r.get("prompt_eval_count") or 0) > NCTX - npred, "czas_s": round(time.time() - t, 1), "cytaty": cytaty(odp, skill), "cytaty2": cytaty2(odp, skill)})
                print(time.strftime("%T"), qid, war, seed, "| done", r.get("done_reason"), "| wej.", r.get("prompt_eval_count"),
                      "| wyj.", r.get("eval_count"), "| ryzyko uciecia:", wyniki[-1]["ryzyko_uciecia"], "| cytaty zle:", sum(not c["jest_w_skillu"] for c in wyniki[-1]["cytaty"]), flush=True)
                json.dump({"wyniki": wyniki}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
finally:
    try:
        if os.environ.get("ZWOLNIJ", "1") != "0":
            post("/api/generate", {"model": MODEL, "keep_alive": 0}, timeout=60)
    except Exception as e:
        print("blad zwolnienia", e)
    print("ps po:", json.load(urllib.request.urlopen(URL + "/api/ps")))
