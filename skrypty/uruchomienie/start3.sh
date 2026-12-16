#!/bin/bash
# basal-serve 3.0.3, mala konfiguracja (15.12, WW „Basal z mniejszą pamięcią”): --graph-memory-gb 4 (grafy na 4 GiB po wagach,
# zamiast pomiaru wolnej pamieci wspolnej GB10). pid zapisuje sam serwer ($$ po exec).
cd ~/basal3
echo $$ > ~/basal3/basal.pid
exec ~/basal3/.venv/bin/basal-serve --model ~/models/basal-3.0-max-FP8 --mode fp8 --llama-graph on --graph-memory-gb 4 --host 127.0.0.1 --port 8091
