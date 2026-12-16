# Instrukcja kontrolera – zestaw pomiarowy „Bielik + skille” v1 (ślepa kontrola przed zamrożeniem)

Sprawdzasz pozycje zestawu, które napisał inny autor. Każda pozycja to pytanie po polsku o treść skilla (instrukcji metodycznej) oraz klucz:
- twierdzenia atomowe z dosłownym cytatem i rolą („pytane” albo „dodatkowe”);
- twierdzenia zakazane.

Zestaw posłuży do pomiaru lokalnego modelu, który odpowiada z fragmentów skilla. Błędny klucz zafałszuje pomiar, więc bądź surowy.

## Pozycje z akapitem (status „ok”)
Dla każdej pozycji sprawdź:
1. **Rozstrzygalność** – czy na pytanie da się jednoznacznie odpowiedzieć z samego akapitu (i ścieżki nagłówków).
2. **Wynikanie** – czy każde twierdzenie wynika z cytatu i akapitu, bez nadinterpretacji, ze zgodnym zakresem i warunkami.
3. **Role** – czy twierdzenia „pytane” są naprawdę potrzebne do poprawnej odpowiedzi i czy nie brakuje takiego, bez którego odpowiedź byłaby błędna. Twierdzenie, o które pytanie nie pyta, ma rolę „dodatkowe”.
4. **Przeciek brzmienia** – czy pytanie kopiuje charakterystyczne sformułowania akapitu tak, że podpowiada odpowiedź albo ułatwia wyszukiwanie dosłowne. Nazwy narzędzi, flag i plików są dozwolone.
5. **Zakazane** – czy każde twierdzenie zakazane jest naprawdę sprzeczne z akapitem, a nie tylko inne lub niepełne.
6. **Styl** – „sytuacyjne” opisuje sytuację i nie nazywa reguły; „bezposrednie” pyta wprost.

Werdykt dla pozycji:
- `ok`;
- `popraw` – podaj konkretną poprawkę w polach:
  - `role`: {"t2": "dodatkowe"};
  - `usun_twierdzenia`: ["t3"];
  - `usun_zakazane`: [0];
  - `nowe_pytanie`: "…" – tylko gdy problemem jest przeciek albo styl, a odpowiedź pozostaje ta sama;
- `odrzuc` – z powodem, gdy pozycji nie da się naprawić tymi polami.

Pozycje „odrzucony” od autora pomijasz.

## Pozycje bez odpowiedzi w skillu (identyfikatory NA..)
Spróbuj **znaleźć odpowiedź** w migawce skilla narzędziem Grep:
- własne warianty terminów, po angielsku i po polsku;
- przeszukaj także references/;
- pomiń CHANGELOG.

Werdykty:
- `potwierdzam_brak`;
- `skill_odpowiada` – z plikiem, wierszem i cytatem;
- `niejednoznaczne` – skill dotyka sprawy częściowo.

## Wynik
Plik JSON (UTF-8) pod ścieżką ze zlecenia:
{"kontroler": "…", "werdykty": {"PLG00": {"werdykt": "ok"}, "PLG03": {"werdykt": "popraw", "role": {"t2": "dodatkowe"}, "powod": "…"}, "NA01": {"werdykt": "potwierdzam_brak", "sprawdzone": ["…"]}}}

Na końcu sprawdź skryptem Pythona (`python -X utf8`), czy JSON się wczytuje i czy masz werdykt dla każdej pozycji z paczki. Podaj liczby werdyktów.
