# Skille na Bieliku – czy polski model otwarty poradzi sobie z instrukcjami pisanymi dla Claude?

Badanie z grudnia 2026 r. (IURIDICO, Wojciech Wołoszyk). Pytanie: czy Bielik 11B v3.2, uruchomiony na jednym serwerze w biurze (NVIDIA GB10), poprawnie odpowiada na pytania o treść skilli – instrukcji metodycznych, według których pracujemy z Claude – i czy da się go połączyć z Claude tak, żeby płatne tokeny szły tylko tam, gdzie są potrzebne.

Plan badania (hipotezy, ramiona, miary, test) zapisano przed zbudowaniem zestawu testowego: [PLAN_BADANIA.md](PLAN_BADANIA.md), z sekcją odstępstw. Przebieg prac, zestaw rozwojowy, pomiary pomocnicze i ograniczenia sprzętowe: [RAPORT_TECHNICZNY.md](RAPORT_TECHNICZNY.md).

## Wyniki (zestaw testowy v2, 120 pozycji)

| Ramię | Opis | Dobre odpowiedzi |
|---|---|---|
| A0 | Bielik bez fragmentów skilla (punkt odniesienia; polecenie zabrania odpowiadać bez fragmentów) | 0 |
| A1 | Bielik + fragmenty z wyszukiwarki, wersja 2 | 73 |
| A2 | Bielik + fragmenty z wyszukiwarki, wersja 3 | 79 |
| A3 | Bielik sam przeszukuje skille przez narzędzia (vLLM) | 30 |
| A4 | Claude Sonnet + te same fragmenty co A2 | 111 |
| K30 | A2, a 30% odpowiedzi najsłabiej ocenionych przez Basal 3.0 zastępuje A4 | 90 |
| K30-Jev | to samo z oceną Jeva 1.14.0 (TypeSafe) | 89 |

- Hipotezy H1 (A2 > A0), H2 (A4 > A2), H3 (A2 > A3), H4a (K30 > A2) i H4b (K30-Jev > A2) potwierdzone dokładnym testem McNemara z poprawką Holma (p_Holm ≤ 0,002).
- Zysk kaskad nie pochodzi z trafności bramek: obie wybierają porażki A2 niewiele lepiej niż losowanie (AUC 0,58). Losowe odesłanie 36 pozycji do Claude daje medianę 89/120 (95%: 84–93).
- Na 89 pozycjach, w których blok fragmentów zawiera wszystkie potrzebne cytaty, A2 ma 63 dobre odpowiedzi, a A4 – 88.
- Drugi oceniający (Claude Opus, losowe 20%): zgodność 112/120, bez ramienia A0 81/89.

Szczegóły i zastrzeżenia: [RAPORT_TECHNICZNY.md](RAPORT_TECHNICZNY.md), sekcja 7. Liczby: [wyniki/podsumowanie_v2.json](wyniki/podsumowanie_v2.json), wynik każdej pozycji w każdym ramieniu: [wyniki/pozycje_v2.csv](wyniki/pozycje_v2.csv).

## Czego tu nie ma

Tekstu skilli, pytań, klucza odpowiedzi, odpowiedzi modeli i uwag oceniających. Klucz zawiera dosłowne cytaty ze skilli, a odpowiedzi modeli je przytaczają; skille są autorskim materiałem IURIDICO i nie są publikowane. Z tego powodu przebiegu nie da się odtworzyć bez własnego zestawu instrukcji – skrypty działają na dowolnym katalogu skilli w formacie Markdown i na zestawie zbudowanym tą samą procedurą.

## Skrypty

| Katalog | Zawartość |
|---|---|
| `skrypty/budowa_zestawu` | losowanie akapitów, walidacja kluczy, zamrożenie zestawu z sumami SHA-256, instrukcje dla autora pytań i kontrolera |
| `skrypty/wyszukiwanie` | wyszukiwarka fragmentów (EuroDense-435M), wersje 2 i 3, pokrycie cytatów w bloku |
| `skrypty/odpowiedzi` | ramiona A0–A3 (Ollama, vLLM z parserami narzędzi Bielika), zadania dla A4 pod neutralnymi identyfikatorami |
| `skrypty/bramki` | bramka Basala (`/v1/systemone`) i bramka Jeva – te same trzy pytania o odpowiedź |
| `skrypty/ocena` | paczki dla ślepych oceniających, instrukcja oceniającego, analiza (McNemar, Holm, bootstrap, diagnostyka bramek) |
| `skrypty/uruchomienie` | skrypty przebiegów na serwerze i strażnicy pamięci |

Ścieżki lokalne, nazwy kont i adresy w skryptach zastąpiono znacznikami w nawiasach ostrych. Klucz API Jeva czytany jest ze zmiennej środowiskowej `TYPESAFE_API_KEY`, a klient Jeva wskazuje zmienna `JEV_PY`.

## Modele i oprogramowanie

Bielik 11B v3.2 Instruct (Q6_K w Ollamie; FP8 w vLLM), EuroDense-435M, Basal 3.0 (basal-3.0-max-FP8, silnik basal 3.0.3), Jev 1.14.0 (TypeSafe), Claude Sonnet i Claude Opus (Anthropic). Sprzęt: jeden serwer z układem NVIDIA GB10 i ok. 121 GiB pamięci wspólnej CPU/GPU, dzielony z innymi usługami.
