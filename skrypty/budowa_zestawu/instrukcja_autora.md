# Instrukcja autora pytań – zestaw pomiarowy „Bielik + skille” v1

Budujesz zestaw do pomiaru lokalnego modelu (Bielik 11B), który odpowiada na pytania o treść skilli – instrukcji metodycznych w Markdown, głównie po angielsku. Każde pytanie i klucz powstają z **jednego wylosowanego akapitu**. Model mierzony nie zobaczy klucza. Dostanie fragmenty skilla wybrane przez wyszukiwarkę i samo pytanie.

## Jak pracować
- Przechodź akapity paczki **w podanej kolejności**.
- Dla każdego zapisz pozycję `ok` albo `odrzucony`.
- Gdy liczba `ok` w danym skillu osiągnie kwotę z nagłówka sekcji, pozostałe akapity tego skilla oznacz `odrzucony` z powodem „kwota osiągnięta”.
- Pełny plik źródłowy możesz przeczytać w migawce `<ŚCIEŻKA_LOKALNA>`. Pytanie i klucz muszą jednak wynikać z **tego akapitu** (wraz ze ścieżką nagłówków).

## Kiedy odrzucić (tylko te powody)
1. Akapit to samo odesłanie („see X”, „→ Read …”) albo spis bez treści.
2. Akapit to sam przykład, dane wzorcowe albo wydruk, bez reguły, procedury ani faktu, o który ktoś by zapytał.
3. Bez kontekstu spoza akapitu i ścieżki nagłówków nie da się ułożyć pytania z jednoznaczną odpowiedzią.
4. Akapit to wyłącznie historia wersji („until 0.40 …, since 0.41 …”) bez obowiązującej reguły.

## Pytanie
- Po polsku, naturalnie, tak jak zapytałby prawnik lingwista albo tłumacz. Zawsze **bez nazwy skilla**.
- Musi dać się rozstrzygnąć z akapitu.
- Nie kopiuj charakterystycznych sformułowań akapitu – parafrazuj. Nazwy narzędzi, flag, plików i baz są dozwolone, gdy użytkownik naturalnie by ich użył.
- Styl `bezposrednie`: pytanie wprost o regułę, procedurę albo fakt.
- Styl `sytuacyjne`: opis konkretnej sytuacji z praktyki, w której reguła rozstrzyga, **bez nazywania reguły**. Przykład: „Kopia lokalna nie znalazła sygnatury wyroku NSA z mojego cytatu. Co wpisać w raporcie?”.

## Klucz
- `twierdzenia` – 1 do 6 twierdzeń **atomowych** (jedno twierdzenie = jedna rzecz do sprawdzenia).
  - `tresc` – po polsku.
  - `cytat` – **dosłowny** podciąg tekstu akapitu w jego języku, 20–300 znaków, skopiowany znak w znak (także ✅ ⚠️ ❌ i backticki). Musi popierać twierdzenie. Kod sprawdzi dosłowność.
  - `rola`:
    - `pytane` – bez tego odpowiedź na pytanie jest błędna albo niepełna; co najmniej 1, najwyżej 4;
    - `dodatkowe` – istotny szczegół z akapitu, o który pytanie nie pyta.
- `zakazane` – 1–2 prawdopodobne błędne odpowiedzi (uogólnienie, odwrócenie, przeniesienie wyjątku na regułę), którym akapit wyraźnie przeczy. Po polsku.
- `typ` – `regula` | `wyjatek` | `procedura` | `fakt`.

## Format wyniku
Plik JSON (UTF-8) pod ścieżką podaną w zleceniu:

```json
{"autor": "paczka X", "pozycje": [
  {"id": "PLG00", "status": "ok", "typ": "regula", "pytanie": "…",
   "twierdzenia": [{"id": "t1", "tresc": "…", "cytat": "…", "rola": "pytane"}],
   "zakazane": ["…"], "uwagi": ""},
  {"id": "PLG01", "status": "odrzucony", "powod": "2: sam przykład …"}
]}
```

Na końcu sprawdź skryptem Pythona (`python -X utf8`):
- czy JSON się wczytuje;
- czy każdy `cytat` jest dosłownym podciągiem tekstu akapitu z paczki (po scaleniu białych znaków do pojedynczej spacji);
- czy liczba `ok` na skill równa się kwocie, chyba że zabrakło akapitów – wtedy napisz to wprost.

Popraw każdy niedosłowny cytat.
