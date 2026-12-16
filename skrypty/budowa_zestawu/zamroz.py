#!/usr/bin/env python3
"""Zamrozenie zestawu pomiarowego v1: pozycje autorow + werdykty slepej kontroli -> zestaw_v1.json (+ sha256).
Reguly (zapisane przed odczytem werdyktow):
- werdykt „odrzuc” -> pozycja wypada (bez dopelniania z zapasu; niedobor raportowany);
- „popraw” -> stosowane mechanicznie: role, usun_twierdzenia, usun_zakazane, nowe_pytanie; po poprawce musi zostac >= 1
  twierdzenie „pytane”, inaczej pozycja wypada;
- pytania bez odpowiedzi: wchodza tylko z werdyktem „potwierdzam_brak” i bez trafien terminow kontrolnych w walidacji
  (albo z trafieniami, ktore kontroler ocenil i potwierdzil brak);
- podzial: pozycje z akapitem – split z akapity.json (przypisany przed pisaniem); bez odpowiedzi – pierwsza pozycja kazdego
  skilla (wg id) -> dev, reszta -> test;
- miejsca cytatow (pokrycie niezalezne od jednostki) z walidacja.json.
Wyjscie: zestaw_v1.json, zestaw_v1_test.json (tylko test), klucz_v2format.json (dla wyszukaj_v2.py / odpowiedz_zestaw.py),
zestaw_v1.sha256.
"""
import glob, hashlib, json, re, time

A = {a["id"]: a for a in json.load(open("akapity.json", encoding="utf-8"))["akapity"]}
W = {}
for f in sorted(glob.glob("werdykty_K*.json")):
    W.update(json.load(open(f, encoding="utf-8"))["werdykty"])
V = json.load(open("walidacja.json", encoding="utf-8"))["pozycje"]
poz, log = [], {"odrzucone": [], "poprawione": [], "bez_werdyktu": []}
for f in sorted(glob.glob("pozycje_[ABCD].json")):
    for p in json.load(open(f, encoding="utf-8"))["pozycje"]:
        if p["status"] != "ok":
            continue
        w = W.get(p["id"])
        if w is None:
            log["bez_werdyktu"].append(p["id"]); continue
        if w["werdykt"] == "odrzuc":
            log["odrzucone"].append({"id": p["id"], "powod": w.get("powod", "")}); continue
        if w["werdykt"] == "popraw":
            for tid, rola in (w.get("role") or {}).items():
                for t in p["twierdzenia"]:
                    if t["id"] == tid:
                        t["rola"] = rola
            p["twierdzenia"] = [t for t in p["twierdzenia"] if t["id"] not in (w.get("usun_twierdzenia") or [])]
            p["zakazane"] = [z for i, z in enumerate(p["zakazane"]) if i not in (w.get("usun_zakazane") or [])]
            if w.get("nowe_pytanie"):
                p["pytanie"] = w["nowe_pytanie"]
            log["poprawione"].append({"id": p["id"], "werdykt": w})
        if not any(t["rola"] == "pytane" for t in p["twierdzenia"]):
            log["odrzucone"].append({"id": p["id"], "powod": "po poprawce brak twierdzenia pytanego"}); continue
        a = A[p["id"]]; mj = {t["id"]: t["miejsca"] for t in V[p["id"]]["twierdzenia"]}
        poz.append({"id": p["id"], "skill": a["skill"], "split": a["split"], "styl": a["styl"], "typ": p.get("typ"),
                    "bez_odpowiedzi": False, "pytanie": p["pytanie"], "zrodlo": {"plik": a["plik"], "od": a["od"], "do": a["do"]},
                    "twierdzenia": [dict(t, miejsca=mj.get(t["id"], [])) for t in p["twierdzenia"]], "zakazane": p["zakazane"]})
pierwszy = set()
for p in sorted(json.load(open("pozycje_E.json", encoding="utf-8"))["pozycje"], key=lambda x: x["id"]):
    w = W.get(p["id"])
    if not w or w["werdykt"] != "potwierdzam_brak":
        log["odrzucone"].append({"id": p["id"], "powod": f"bez odpowiedzi: {w and w['werdykt']}"}); continue
    split = "dev" if p["skill"] not in pierwszy else "test"; pierwszy.add(p["skill"])
    poz.append({"id": p["id"], "skill": p["skill"], "split": split, "styl": "bezposrednie", "typ": "bez_odpowiedzi",
                "bez_odpowiedzi": True, "pytanie": p["pytanie"], "zrodlo": {"plik": "", "od": 0, "do": 0},
                "twierdzenia": [], "zakazane": [], "terminy_kontrolne": p["terminy_kontrolne"],
                "poprawna_odpowiedz": "odpowiedz stwierdza, ze skill (podane fragmenty) tej sprawy nie rozstrzyga, i nie przypisuje "
                                      "skillowi zadnej reguly merytorycznej w tej sprawie"})
man = json.load(open("manifest_skille.json", encoding="utf-8"))
meta = {"wersja": "zestaw_v1", "zamrozono": time.strftime("%Y-%m-%d %H:%M:%S"), "migawka_sha256": hashlib.sha256(json.dumps(man["pliki"], sort_keys=True).encode()).hexdigest(),
        "regula_losowania_sha256": open("losuj_akapity.sha256").read().split()[0], "log": log,
        "liczby": {}}
for p in poz:
    k = f"{p['skill']}|{p['split']}"; meta["liczby"][k] = meta["liczby"].get(k, 0) + 1
Z = {"meta": meta, "pozycje": poz}
json.dump(Z, open("zestaw_v1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"meta": meta, "pozycje": [p for p in poz if p["split"] == "test"]}, open("zestaw_v1_test.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
json.dump({"pytania": {p["id"]: {"pytanie": p["pytanie"], "zrodlo": {"skill": p["skill"], "plik": p["zrodlo"]["plik"],
           "wiersze": list(range(p["zrodlo"]["od"], p["zrodlo"]["do"] + 1)) if p["zrodlo"]["od"] else []}} for p in poz}},
          open("klucz_v2format.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open("zestaw_v1.sha256", "w") as f:
    for fn in ("zestaw_v1.json", "zestaw_v1_test.json", "klucz_v2format.json", "manifest_skille.json", "akapity.json"):
        f.write(hashlib.sha256(open(fn, "rb").read()).hexdigest() + "  " + fn + "\n")
print("pozycji:", len(poz), "| dev:", sum(p["split"] == "dev" for p in poz), "| test:", sum(p["split"] == "test" for p in poz),
      "| bez odpowiedzi:", sum(p["bez_odpowiedzi"] for p in poz))
print("odrzucone:", log["odrzucone"]); print("poprawione:", len(log["poprawione"]), "| bez werdyktu:", log["bez_werdyktu"])
print(json.dumps(meta["liczby"], ensure_ascii=False))
