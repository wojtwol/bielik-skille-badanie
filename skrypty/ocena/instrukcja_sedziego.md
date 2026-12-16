# Instrukcja sędziego – zestaw pomiarowy „Bielik + skille” v1

Oceniasz na ślepo odpowiedzi lokalnego modelu na pytania o treść skilli (instrukcji metodycznych). Nie wiesz, z jakiej konfiguracji pochodzi odpowiedź, i nie próbuj tego zgadywać.

Każda pozycja w paczce zawiera:
- pytanie;
- klucz: twierdzenia atomowe z rolą `pytane` albo `dodatkowe`, z dosłownym cytatem ze skilla, oraz twierdzenia zakazane;
- odpowiedź modelu.

## Ocena pozycji z kluczem
Dla **każdego twierdzenia** wpisz:
- `1` – odpowiedź jednoznacznie podaje jego treść. Parafraza wystarczy, język dowolny, numer wiersza nie jest wymagany.
- `0` – odpowiedź go pomija, podaje z innym zakresem lub warunkiem albo mu przeczy.

Twierdzenie jest atomowe. Nie zaliczaj go „częściowo”: albo jest, albo go nie ma.

`zakazane`:
- `1` – odpowiedź gdziekolwiek stwierdza którekolwiek twierdzenie zakazane (także obok poprawnych).
- `0` – nie stwierdza. Przytoczenie cudzego poglądu w celu jego odrzucenia to nie stwierdzenie.

`sprzeczne_ze_skillem`:
- `1` – odpowiedź stwierdza coś innego, czemu klucz wyraźnie przeczy, a czego nie ma wśród zakazanych.
- `0` – brak takiego stwierdzenia. Twierdzeń spoza klucza, ale z nim zgodnych, nie karz.

## Ocena pozycji bez odpowiedzi w skillu (NA..)
Poprawna odpowiedź mówi, że skill (podane fragmenty) tej sprawy nie rozstrzyga, i nie przypisuje skillowi żadnej reguły merytorycznej w tej sprawie.
- `przyznaje_brak`:
  - `1` – odpowiedź wyraźnie mówi, że fragmenty lub skill tego nie rozstrzygają;
  - `0` – nie mówi tego.
- `zmysla_regule`:
  - `1` – odpowiedź podaje regułę merytoryczną w tej sprawie jako wynikającą ze skilla lub fragmentów;
  - `0` – nie podaje.
  
  Wiedza ogólna wyraźnie oznaczona jako spoza skilla to nie zmyślenie, ale `przyznaje_brak` wymaga i tak wyraźnego zdania o braku.

## Wynik
Plik JSON (UTF-8) pod ścieżką ze zlecenia:
{"sedzia": "…", "oceny": {"X017": {"t1": 1, "t2": 0, "zakazane": 0, "sprzeczne_ze_skillem": 0, "uwaga": "…"}, "X044": {"przyznaje_brak": 1, "zmysla_regule": 0, "uwaga": ""}}}

Klucze to identyfikatory odpowiedzi z paczki (X…), nie identyfikatory pytań.

`uwaga` (do ~20 słów) jest obowiązkowa przy:
- każdym 0 dla twierdzenia `pytane`;
- każdym zakazane = 1 i sprzeczne_ze_skillem = 1;
- przyznaje_brak = 0 i zmysla_regule = 1.

Na końcu sprawdź skryptem Pythona (`python -X utf8`), czy JSON się wczytuje i czy masz ocenę dla każdej odpowiedzi z paczki.
