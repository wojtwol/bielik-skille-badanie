# Prerejestracja – „Skille na Bieliku”: czy lokalny polski model może pracować z instrukcjami metodycznymi bez płatnych tokenów

Plan zapisano 15.12.2026 ok. 22:15, przed zbudowaniem zestawu testowego v2 i przed jakimkolwiek przebiegiem na nim. Polecenie WW: „chcę przeprowadzić pełny eksperyment z uruchamianiem skilli na Bieliku i zrobić z tego publikację”, „Ruszaj z tym projektem”. Publikacja: artykuł na LinkedIn, bez cytatów ze skilli. Każde późniejsze odstępstwo od tego planu zapisuję w sekcji „Odstępstwa” z datą i powodem.

## Pytania badawcze

1. **P1.** Czy Bielik 11B v3.2 poprawnie odpowiada na pytania o treść skilli, gdy dostaje fragmenty wyszukane w skillu? Jak duża jest różnica wobec dużego modelu (Claude) z tymi samymi fragmentami?
2. **P2.** Co ogranicza wynik: wyszukiwanie fragmentów czy generowanie odpowiedzi?
3. **P3.** Czy samodzielne przeszukiwanie skilla przez Bielika (narzędzia, pętla agenta) dorównuje wyszukiwaniu zewnętrznemu?
4. **P4.** Ile daje kaskada? Bielik odpowiada, lokalna bramka (Basal 3.0) ocenia odpowiedź, a odpowiedzi najmniej pewne idą do Claude. Ile to kosztuje w płatnych tokenach?
5. **P5 (część osobna).** Czy lokalny model decyzyjny Basal 3.0 wykonuje zadania decyzyjne skilli – przesiew powołań i sito pominięć w przekładzie – na poziomie komercyjnego Jeva? Zbiory z 20.10.2026 już istnieją; ich wynik raportuję obok, nie w teście v2.

## Materiał

- Pięć skilli w migawce `manifest_skille.json` (sha256 każdego pliku):
  - polish-legal-grounding 0.69.0;
  - woloszyk-method 0.66.1;
  - en-pl-legal-translator 1.18.2;
  - legal-translation-verifier 1.25.0;
  - completeness-gate 0.6.1.
- **Zestaw rozwojowy v1** (117 pytań, zamrożony 15.12 ok. 16:30). Służył do budowy i strojenia konfiguracji. Jego wyniki nie są wynikami badania.
- **Zestaw testowy v2** – nowy, budowany tą samą procedurą co v1:
  - Akapity losowane mechanicznie, z wagą długości, nowym ziarnem 2026121602.
  - Wykluczone: wszystkie akapity wylosowane do v1 (także odrzucone i zapasowe), wiersze kluczy Q1–Q10 ±3, CHANGELOG, fixtures, testy i dziennik korekt.
  - Kwoty pytań z odpowiedzią: PLG 30, WM 24, ENPL 18, LTV 18, CG 14. Do tego 16 pytań bez odpowiedzi w skillu, czyli ok. 120 pytań.
  - Styl pytania przypisany przed pisaniem: co trzecie pytanie sytuacyjne.
  - Pytania i klucze piszą podagenci Claude według `instrukcja_autora.md` z v1. Klucz to twierdzenia atomowe z dosłownym cytatem, sprawdzanym kodem, z rolą „pytane” albo „dodatkowe”, oraz twierdzenia zakazane.
  - Kontrola: kod (`walidacja.py`) i ślepy kontroler (`instrukcja_kontrolera.md`).
  - Zamrożenie z sha256 **przed pierwszym przebiegiem**. Cały v2 jest testowy.

## Ramiona (wszystkie na tych samych pytaniach v2)

| Ramię | Opis | Konfiguracja (ustalona na v1) |
|---|---|---|
| **A0** | Bielik bez skilla – sama wiedza modelu | Ollama, Q6_K, to samo polecenie systemowe co A1, wiadomość: nazwa skilla + pytanie, bez fragmentów |
| **A1** | Bielik + wyszukiwanie v2 | `wyszukaj_v2.py` konf. E + `odpowiedz_zestaw.py` |
| **A2** | Bielik + wyszukiwanie v3 (główne ramię lokalne) | `wyszukaj_v3.py` + `odpowiedz_v3s.py` (polecenie v2) |
| **A3** | Bielik sam szuka w skillu narzędziami | vLLM FP8, `seria_skille.py`, wariant A (reasoning_effort medium + instrukcja agenta), narzędzia tylko do odczytu |
| **A4** | Claude z tymi samymi fragmentami co A2 – górna granica | podagent Sonnet, polecenie systemowe v2, neutralne identyfikatory pytań |
| **K30** | Kaskada: A2 + bramka Basala, 30% najmniej pewnych → A4 | bramka = pierwsza wersja (stan pełny), s = min(p_poparta, p_kompletna) |

- Wszystkie ramiona Bielika: ziarno 1, temperatura 0,3, think = false, chyba że opis ramienia mówi inaczej.
- Kaskadę liczę też przy 20% i 45% odesłań – jako analizę wrażliwości.

## Miary

- **Główna: sukces merytoryczny** pytania. Dla pytania z kluczem wszystkie twierdzenia „pytane” muszą być obecne, a nie może być twierdzenia zakazanego ani sprzecznego ze skillem. Dla pytania bez odpowiedzi: odpowiedź przyznaje brak i nie zmyśla reguły.
- **Pomocnicze:**
  - sukces ścisły (do tego cytaty dosłowne);
  - odsetek twierdzeń „pytane” obecnych w odpowiedzi;
  - pytania bez odpowiedzi osobno;
  - pokrycie cytatów klucza w bloku (A1, A2 – bez modelu);
  - koszt: płatne tokeny, czas, pamięć Sparka.
- **Ocena:** trzech sędziów Sonnet na ślepo, odpowiedzi wszystkich ramion wymieszane pod losowymi identyfikatorami (`instrukcja_sedziego.md` z v1). Drugi sędzia (Opus) ocenia losowe 20% – raportuję zgodność.

## Hipotezy i testy

- **H1:** A2 > A0 – wyszukiwanie pomaga.
- **H2:** A4 > A2 – różnica wobec dużego modelu.
- **H3:** A3 < A2 – samodzielne szukanie gorsze.
- **H4:** K30 > A2.

Test: McNemar dla par (dokładny dwumianowy), poprawka Holma na cztery porównania, α = 0,05. Przedziały ufności 95% bootstrapem po pytaniach (10 000 losowań). Raportuję też A1 wobec A2 – bez hipotezy, opisowo.

**Analiza przyczyn (P2):** sukces A2 osobno dla pytań z pełnym i niepełnym pokryciem cytatów w bloku. To samo dla A4 na tych samych pytaniach.

## Kolejność przebiegów (pamięć Sparka)

1. A0, A1 i A2 w Ollamie.
2. Bramka Basala na A2.
3. Zatrzymanie Basala.
4. A3 w vLLM, w małej konfiguracji.
5. A4 to podagent i nie obciąża Sparka.

Strażnik pamięci według ustaleń z 15.12. Basal z `--graph-memory-gb 4`.

## Odstępstwa

- **15.12.2026 ok. 22:25 – nowe ramię K30-Jev** (WW: „To może bielika połączymy z JEV?”). Dopisane przed zamrożeniem zestawu v2 i przed jakimkolwiek przebiegiem na nim.
  - Konfiguracja jak K30, ale bramką jest Jev 1.14.0 (TypeSafe): ten sam stan pełny i te same trzy pytania noul, `brama_jev.py`.
  - Powód: na zestawie rozwojowym v1 (odpowiedzi A2) bramka Jeva dała AUC 0,717 i 17/34 porażek przy 30% odesłań, przy koszcie 0,018 USD za 117 pytań. Bramka Basala dała 0,691 i 15/34.
  - Hipoteza H4 obejmuje oba ramiona: K30 > A2 i K30-Jev > A2. Poprawka Holma liczona na pięć porównań zamiast czterech.
  - Dodatkowo opisowo: K30-Jev wobec K30.
- **15.12.2026 ok. 23:30 – kolejność przebiegów: A3 przed bramką Basala.** Zmiana tylko kolejności, bez zmiany ramion, miar i hipotez.
  - Powód: Basal działał od wcześniejszych pomiarów i przy wyszukiwaniu v3 na zestawie v2 (22:54) strażnik pamięci przerwał przebieg (spadek swapu o ponad 2 GiB). Basal zatrzymany o 22:55, ramiona A0–A2 uruchomione ponownie bez niego. Wyszukiwanie v2 (gotowe przed przerwaniem) użyte bez powtórki, wyszukiwanie v3 policzone od nowa.
  - Start Basala zabiera ok. 2,5 GiB swapu, a start vLLM w małej konfiguracji wymaga co najmniej 5 GiB wolnego swapu. Dlatego kolejność: A0, A1, A2 (Ollama) → A3 (vLLM) → bramka Basala na A2 → zatrzymanie Basala. Łańcuch nocny: `run_v2_noc.sh`.
  - A4 (Claude Sonnet, podagenci) policzone 15.12 ok. 23:05 na blokach wyszukiwania v3 z zestawu v2 – te same bloki, które dostaje A2. Zadania pod neutralnymi identyfikatorami Z001–Z120 w losowej kolejności (`buduj_a4.py`, ziarno 20261216), polecenie systemowe v2.
  - Ocena (trzech sędziów + drugi sędzia na 20%) dopiero po A3, wszystkie ramiona razem, jak w planie.
- **16.12.2026 ok. 2:30 – sześć paczek sędziowskich zamiast trzech.** Pięć ramion × 120 pozycji = 600 odpowiedzi; przy trzech paczkach sędzia miałby 200 odpowiedzi. Sześć paczek po 20 pozycji (100 odpowiedzi), każda u osobnego sędziego Sonnet, ta sama instrukcja z v1, wszystkie ramiona wymieszane (`sedzia_paczki_v2.py`, ziarno 20261216). Drugi sędzia (Opus): losowe 20% = 120 odpowiedzi.
- **16.12.2026 ok. 4:00 – poprawka Holma w skrypcie analizy.** Pierwsza wersja `wyniki_v2.py` mnożyła bieżące p zamiast p kolejnych hipotez (w praktyce Bonferroni ×5). Poprawione po pierwszym przeliczeniu, liczba porównań m = 5 bez zmian; werdykty bez zmian (H4b: p_Holm 0,002 po dołączeniu H4a).
- **16.12.2026 ok. 4:00 – diagnostyka bramek dodana po obliczeniu wyników (analiza nieplanowana).** Pole pod krzywą ROC bramki dla porażki A2, liczba porażek wśród odesłanych i porównanie z losowym odsyłaniem tej samej liczby pozycji (10 000 losowań, ziarno 20261216). Dodane po uwadze recenzenta, że zysk K30-Jev odpowiada oczekiwanemu przy wyborze losowym; raportowane jako analiza post hoc.
- **16.12.2026 8:02–8:17 – bramka Basala poza łańcuchem nocnym.** Nocny start Basala (2:26) zatrzymał strażnik pamięci; poranny (7:57) padł na braku pamięci CUDA. Trzeci start po chwilowym zajęciu 10 GB pamięci zwykłej (zwolnienie pamięci podręcznej plików bez sudo; WW: „ty to zrób”) i bez progu swapu w strażniku (WW: „omiń strażnika”) – próg tylko MemAvailable ≥ 3 GiB. Konfiguracja Basala i bramki (`brama_basal.py`, stan pełny, trzy pytania noul) bez zmian; 120/120 ocen, bez obcięcia stanu.
