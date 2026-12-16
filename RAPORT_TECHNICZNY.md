# Dziennik eksperymentów – „Skille na Bieliku” (materiał do artykułu i raportu technicznego)

Stan na 15.12.2026, ok. 22:30. Liczby pochodzą z plików wyników (Spark `~/bielik-vllm/`, `~/basal3/`, scratchpad sesji). Pełne zapisy przebiegu są w notatce grupy `bielik_3.2_vllm_wyniki.md`.

Decyzja WW: w publikacji nie ma cytatów ze skilli. Wyniki z zestawu rozwojowego (v1) to etap rozwoju, nie wynik badania. Wynikiem badania jest dopiero przebieg na zestawie testowym v2 według `PREREJESTRACJA.md`.

## 0. Sprzęt i modele

- **Sprzęt:** NVIDIA DGX Spark (GB10, 128 GB pamięci wspólnej CPU/GPU). Na tym samym serwerze stale działają serwer baz orzecznictwa (sparkd), PostgreSQL i model PolDense.
- **Bielik 11B v3.2 Instruct** (SpeakLeash, Apache-2.0):
  - Ollama, GGUF Q6_K: nie przekazuje wywołań narzędzi i nie przyjmuje schematu JSON;
  - vLLM 0.32, FP8 z parserami bielik-tools: wywołania narzędzi, JSON i sterowanie rozumowaniem działają.
- **Wyszukiwarka:** EuroDense-435M (model wektorowy PL+EN).
- **Basal 3.0-max-FP8** (model decyzyjny na bazie Bielika, Apache-2.0):
  - silnik 3.0.3;
  - na Sparku tylko z ograniczeniem `--graph-memory-gb 4`;
  - start 333 s, w szczycie ok. 35 GB, po rozruchu 21,4 GB.
- **Jev 1.14.0** (TypeSafe, API komercyjne) – punkt odniesienia dla decyzji.
- **Claude** (Sonnet, Opus) – górna granica jakości, sędziowie i autor zestawów.

## 1. Bielik sam szuka w skillu (pętla agenta, vLLM)

- **Ustawienie:** 6 pytań × 2 warianty × 3 przebiegi; narzędzia tylko do odczytu: lista skilli, wyszukiwanie frazy, czytanie wierszy.
- **Wynik:** 14/36 poprawnych.
  - Gdy model trafił we właściwy fragment: 13/14.
  - Gdy nie trafił: 1/22.
  - 14 razy fałszywe „skill tego nie zawiera”.
- **Wniosek:** słabym ogniwem jest szukanie, nie czytanie.

## 2. Wyszukiwarka wektorowa podaje fragmenty, Bielik odpowiada

- **v1** (wiersze skilla, 5 najlepszych): 22/36 na tych samych 6 pytaniach.
- **v2** (10 najlepszych, sąsiednie wiersze, bez nagłówków jako trafień, bez nazwy skilla w zapytaniu):
  - 31/36 – wynik w próbie, bo konfiguracja powstała po obejrzeniu błędów;
  - na 4 nowych pytaniach 18/24 w głównych twierdzeniach, 8/24 z kompletem szczegółów.

## 3. Zestaw rozwojowy v1

- **Budowa:**
  - 117 pytań z 5 skilli, w tym 3 skille niewidziane przy projektowaniu;
  - 104 pytania z kluczem (284 twierdzenia wymagane), 13 bez odpowiedzi w skillu;
  - akapity losowane mechanicznie, a pytania i klucze pisali podagenci Claude;
  - ślepa kontrola kluczy, zamrożenie z sha256.
- **Ocena:** trzech sędziów Sonnet na ślepo, odpowiedzi ramion wymieszane. Drugi sędzia (Opus) ocenił 20% odpowiedzi; zgodność werdyktu 28/31, 26/29 i 21/23 w trzech turach. Ponowna ocena próbki v2: 28/30, bez dryfu.
- **Wyniki na v1** (merytorycznie: komplet twierdzeń wymaganych, bez twierdzeń zakazanych i sprzecznych):

  | Konfiguracja | Z kluczem | Bez odpowiedzi | Razem |
  |---|---|---|---|
  | Bielik + wyszukiwanie v2 | 69/104 | 12/13 | 81/117 |
  | Bielik + wyszukiwanie v3 + nowe polecenie („odpowiedz wprost…”) | 67/104 | 9/13 | 76/117 |
  | **Bielik + wyszukiwanie v3 + polecenie v2** | **72/104** | 11/13 | **83/117** |
  | Claude Sonnet z tymi samymi fragmentami v2 (42 pytania robocze) | 34/37 | 5/5 | 39/42 |

- **Pokrycie** (cytat twierdzenia wymaganego w bloku, bez modelu): v2 81%, v3 89%.
- **Gdy blok zawiera wszystkie potrzebne cytaty:** Bielik ok. 75% (58/77 v2, 67/90 v3s), Claude 29/29. Wąskim gardłem jest generowanie, nie wyszukiwanie.
- **Nowe polecenie zaszkodziło:** zmyślanie reguł przy pytaniach bez odpowiedzi.
- **Dosłowność cytatów:** Bielik około 10% odpowiedzi z cytatem niedosłownym. Claude częściej skraca cytaty („…”).

## 4. Bramka jakości odpowiedzi Bielika (do kaskady)

- **Proste sygnały** (rozbieżność trzech przebiegów, cytat niedosłowny, „nie rozstrzyga”):
  - odsyłają 45% pytań;
  - na pytaniach roboczych 37/42 wobec średnio 35,2 przy odesłaniu losowym – prawie losowo.
- **Basal 3.0** (pytanie, fragmenty, odpowiedź; trzy pytania tak/nie):
  - pole pod krzywą ROC 0,691;
  - przy 30% odesłań łapie 15/34 porażek;
  - skrócenie stanu i ocena zdań osobno pogorszyły wynik (0,653–0,661).
- **Jev 1.14** (ten sam stan i pytania):
  - pole pod krzywą ROC **0,717**;
  - przy 30% odesłań łapie **17/34 (50%)** porażek;
  - koszt **0,018 USD za 117 pytań**.

## 5. Basal wobec Jeva na zadaniach decyzyjnych skilli (zbiory z 20.10.2026)

- **Przesiew powołań** (295 fragmentów orzeczeń NSA/WSA z CBOSA):

  | | Jev | Qwen 27B | Basal |
  |---|---|---|---|
  | Zgodność z Jevem | – | 93,6% (κ 0,866) | 93,6% (κ 0,862) |
  | F1 wobec oznaczenia zastępczego | 0,965 | 0,970 | 0,955 |
  | Przypadki niepewne | 3,4% | 4,9% | 0,6% |

  Basal częściej alarmuje na wyrost.

- **Sito pominięć w przekładzie** (38 dokumentów UE EN→PL z wadami wstawionymi; część odłożona; brzmienie v1, okno ±1):
  - pominięte całe zdanie: pole pod krzywą ROC Basal 0,996, Jev 0,999;
  - wstawione zdanie: 1,000 i 1,000;
  - pominięta część zdania: 0,727 i 0,899;
  - zaprzeczenie: 0,763/0,864 wobec 0,935/0,980;
  - fałszywe alarmy na zdaniach kontrolnych: 1,2–2,0% wobec 0,2–0,6%;
  - pełne akapity (62 strony, 949 zdań), Basal / Jev / Qwen:
    - fałszywy kod 2 na zdanie: 0,63% / 0,74% / 0,63%;
    - pas: 3,4% / 5,4% / 3,1%;
    - strony z fałszywym kodem 2: 9,7% / 6,5% / 8,1%;
    - mediana czasu zadania: 0,44 s / 0,61 s / 2,1 s;
  - progi z 20.10 (≤ 1% / ≤ 10% / ≤ 15%) spełnione. Werdykt jak dla Jeva 20.10: „sito pominięć zdań i wtrętów” (pkt 2 prerejestracji z 20.10). Pominiętej części zdania Basal nie łapie (przepuszczone 77%, Jev 50%).
- **Wniosek:**
  - Basal dorównuje Jevowi w przesiewie powołań oraz przy pominiętych i wstawionych całych zdaniach;
  - nie dorównuje mu przy drobnych pominięciach i zaprzeczeniach.

## 6. Ograniczenia sprzętowe (do raportu, nie do artykułu)

- Na jednym Sparku obok stałych usług Basal w domyślnej konfiguracji (ok. 35 GB) wypycha cudze strony do swapu.
- Pomogło dopiero ograniczenie `--graph-memory-gb 4`. Start i tak kosztuje ok. 2,5 GiB swapu (15.12 21:30); 16.12 o 2:26 ten sam start zabrał 4,7 GiB w 61 s i strażnik go zatrzymał – koszt jest zmienny, więc Basala nie uruchamiać w nocy, gdy nikt nie zwolni swapu. 16.12 rano po swapoff: start padł na braku pamięci CUDA – CUDA na GB10 widzi tylko MemFree (21 GB), a Basal buduje model najpierw w bf16 (ok. 22 GB); po chwilowym zajęciu 10 GB pamięci zwykłej start się udał i zabrał ok. 10 GiB swapu.
- Bielik w Ollamie (11,8 GB) mieści się bez szkody.
- Drugi Spark rozwiązałby pamięć, nie jakość.

## 7. Zestaw testowy v2 – wyniki (15–16.12.2026)

**Materiał.** 120 pozycji, wszystkie testowe: 104 z kluczem (290 twierdzeń „pytane”), 16 bez odpowiedzi w skillu. Akapity wylosowane z wykluczeniem wszystkich 156 akapitów v1. Ślepa kontrola kluczy: K1 – 38 ok, 16 poprawek; K2 – 43 ok, 7 poprawek, 16/16 pytań bez odpowiedzi potwierdzonych. Zamrożenie 15.12 ok. 22:50 (`zestaw_v2.sha256`), przed pierwszym przebiegiem.

**Ramiona (po 120 odpowiedzi, ziarno 1):**
- A0 – Bielik v3.2 Q6_K (Ollama) bez fragmentów; średnio 1,3 tys. tokenów wejścia.
- A1 – wyszukiwanie v2 + polecenie v2; 4,5 tys. tokenów wejścia.
- A2 – wyszukiwanie v3 + polecenie v2; 4,8 tys. tokenów wejścia.
- A3 – Bielik v3.2 FP8 (vLLM, mała konfiguracja) sam szuka przez narzędzia; 70,6 s na pytanie, 13/120 odpowiedzi pustych (tura zakończona bez tekstu i bez wywołania narzędzia).
- A4 – Claude Sonnet z tymi samymi blokami co A2, neutralne identyfikatory Z001–Z120.
- K30-Jev – A2, a 30% pozycji o najniższym min(p_poparta, p_kompletna) z bramki Jeva zastąpione odpowiedzią A4. Bramka: 120 wywołań, 0,019 USD.
- K30 – to samo z bramką Basala 3.0 (lokalnie na Sparku, 120 odpowiedzi w 547 s). Policzone 16.12 rano: nocny start zatrzymał strażnik, poranny przy MemFree 21 GB padł na braku pamięci CUDA, trzeci (po zajęciu na chwilę 10 GB pamięci zwykłej, WW: „ty to zrób”, bez progu swapu – WW: „omiń strażnika”) wystartował; zajął ok. 10 GiB swapu.

**Ocena.** Sześć paczek po 100 odpowiedzi, sześciu sędziów Sonnet na ślepo, wszystkie ramiona wymieszane. Drugi sędzia Opus na losowych 120 odpowiedziach: zgodność sukcesu 112/120 (93%), bez A0 (same zera, zgodność trywialna) 81/89 (91%). Według ramion: A0 31/31, A1 21/23, A2 21/23, A3 19/21, A4 20/22. Łączna liczba sukcesów w próbie identyczna u obu sędziów (50 i 50).

| Ramię | Merytorycznie | 95% (bootstrap) | Z kluczem | Bez odpowiedzi | Twierdzenia pytane | Ściśle |
|---|---|---|---|---|---|---|
| A0 | 0/120 | 0–0% | 0/104 | 0/16 | 3/290 | 0/120 |
| A1 | 73/120 | 53–69% | 60/104 | 13/16 | 230/290 | 72/120 |
| A2 | 79/120 | 58–74% | 65/104 | 14/16 | 231/290 | 79/120 |
| A3 | 30/120 | 18–33% | 15/104 | 15/16 | 62/290 | 27/120 |
| A4 | 111/120 | 88–97% | 95/104 | 16/16 | 274/290 | 83/120 |
| K30 (Basal) | 90/120 | 68–83% | 74/104 | 16/16 | – | – |
| K30-Jev | 89/120 | 66–82% | 73/104 | 16/16 | 247/290 | 81/120 |

Wrażliwość progu: Jev – 20% odesłań 87/120, 45% – 94/120; Basal – 85/120 i 96/120.

**Bramka Jeva na v2 nie odróżnia porażek od sukcesów.** Pole pod krzywą ROC dla porażki A2 wynosi 0,582 (na v1: 0,717). Wśród 36 odesłanych jest 15 z 41 porażek A2, losowo oczekiwane 12,3. Losowe odesłanie 36 pozycji (10 000 losowań) daje medianę 89/120, 95%: 84–93, a bramka 89/120. Przy 20% bramka 87, losowo mediana 85 (82–89); przy 45% bramka 94, losowo 93 (89–98). Zysk kaskady bierze się z przewagi Claude nad Bielikiem (A4 lepsze w 33 pozycjach, gorsze w 1), a nie z trafnego wyboru pozycji. Wynik bramki z v1 nie przeniósł się na v2. Remisy na progu (Jev podaje prawdopodobieństwa z dwoma miejscami po przecinku): 2 pozycje, wynik K30-Jev 88–89 zależnie od rozstrzygnięcia.

**Bramka Basala na v2 też nie.** AUC 0,580 (na v1: 0,691). Wśród 36 odesłanych 16 z 41 porażek A2 (losowo 12,3); wynik 90/120 wobec mediany losowej 89 (84–93), P(losowe ≥ bramka) = 0,34. Przy 20%: 85 wobec 85; przy 45%: 96 wobec 93 (89–98). Obie bramki – płatna i lokalna – wypadają na v2 jak losowanie.

**Hipotezy (McNemar dokładny, Holm na 5 porównań):**
- H1 A2 > A0: 79 : 0, p_Holm < 0,001 – potwierdzona.
- H2 A4 > A2: 33 : 1, p_Holm < 0,001 – potwierdzona.
- H3 A2 > A3: 55 : 6, p_Holm < 0,001 – potwierdzona.
- H4b K30-Jev > A2: 10 : 0, p = 0,002, p_Holm = 0,002 – potwierdzona formalnie, ale zysk nie pochodzi z bramki (niżej).
- Poprawka Holma: pierwsza wersja skryptu mnożyła bieżące p zamiast p kolejnych hipotez (w praktyce Bonferroni ×5). Poprawione 16.12, werdykty bez zmian. Liczba porównań m = 5 zostaje stała, także dopóki brak H4a.
- H4a K30 (Basal) > A2: 11 : 0, p = 0,001, p_Holm = 0,002 – potwierdzona formalnie, z tym samym zastrzeżeniem co H4b.
- Opisowo K30-Jev wobec K30: 5 : 6, p = 1,0 – bez różnicy.
- Opisowo A1 wobec A2: 13 : 19, p = 0,38 – nowe wyszukiwanie bez istotnej różnicy (jak na v1: 69 wobec 72/104).

**P2 – gdzie leży wąskie gardło.** Pozycje, w których blok A2 zawiera wszystkie cytaty twierdzeń „pytane” (89/104): Bielik 63/89 (71%), Claude 88/89 (99%). Pozycje z niepełnym blokiem (15/104): Bielik 2/15, Claude 7/15. Pokrycie cytatów w bloku v3: 258/290 (89%), v2: 244/290 (84%). Większość porażek Bielika to czytanie i odpowiadanie na podstawie poprawnych fragmentów, nie wyszukiwanie.

**Koszt kaskady w płatnych tokenach.** Przy 30% odesłań do Claude trafia 36 pytań, ok. 352 tys. znaków wejścia i 55 tys. znaków wyjścia, czyli 29% wolumenu A4 (1,20 mln znaków wejścia dla 120 pytań). Do tego bramka Jeva 0,019 USD.

**Zastrzeżenia.**
- A0 to punkt odniesienia odmowy, nie miara wiedzy Bielika: polecenie systemowe zabrania odpowiadania bez fragmentów, więc H1 jest prawdziwa niemal z konstrukcji. A0 ma 0/16 także przy pytaniach bez odpowiedzi w skillu: Bielik pisał „nie mam dostępu do fragmentów”, a sędziowie, w tym Opus, zgodnie z instrukcją nie uznali tego za stwierdzenie, że skill sprawy nie rozstrzyga.
- Miara „ściśle” (skaner cytatów z prerejestracji) obniża wynik Claude ze 111 do 83. Claude ujmuje w cudzysłów także parafrazy, etykiety i fragmenty z opuszczeniem. Wariant skanera dzielący cytat na wielokropku (opuszczenie) daje 85/120 – obraz bez zmian (`scisle_wrazliwosc.txt`). U Bielika miara „ściśle” prawie nie różni się od merytorycznej.
- Jeden przebieg (ziarno 1) na ramię.
- Sędziowie to modele Claude, a A4 to Claude. Ocena była ślepa, zgodność z drugim sędzią w A4 wynosi 20/22.
- A4 nie miało warunków identycznych z A2. Każdy podagent dostał 40 zadań w jednym kontekście (bloki innych zadań z tych samych skilli były w zasięgu wzroku; jeden podagent zgłosił i usunął wtrącenie z innego zadania w Z097). Nakładka zlecenia dodała „zwięźle i kompletnie”, czego Bielik nie dostał. Sprawdzenie: w 7 sukcesach A4 przy niepełnym bloku brakujący cytat występuje w innym zadaniu tej samej części tylko w 2 pozycjach (TPLG29 – A2 też sukces; TWM00 – A2 porażka). W H2 może to dotyczyć najwyżej 1 z 33 par, werdykt bez zmian. Powtórka A4 po jednym zadaniu na wywołanie – niewykonana.
- A3: 13/120 odpowiedzi pustych. Pętla działała z reasoning_effort=medium i limitem 2000 tokenów; prawdopodobna przyczyna to rozumowanie zużywające limit (finish_reason nie był zapisywany – do sprawdzenia w następnej wersji pętli). H3 (55 : 6) zachodzi niezależnie od tego, ale wynik 30/120 trzeba podawać z tym zastrzeżeniem.

## 8. Do zrobienia

- Raport techniczny i artykuł na LinkedIn (bez cytatów ze skilli).
- Sito: fałszywe alarmy na stronę.
