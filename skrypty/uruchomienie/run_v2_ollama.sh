#!/bin/bash
# Badanie „Skille na Bieliku” – zestaw testowy v2: wyszukiwanie (v2 konf. E, v3) i ramiona Ollamy A0, A1, A2 (PREREJESTRACJA.md).
set -e
cd ~/bielik-vllm
Z=zestaw/v2
echo "[$(date +%T)] wyszukiwanie v2"
~/poldense/.venv/bin/python wyszukaj_v2.py skille $Z/wyszukiwanie_v2_A1.json $Z/klucz_v2format_v2.json 2>&1 | grep -E "zapisano|Traceback"
echo "[$(date +%T)] wyszukiwanie v3"
~/poldense/.venv/bin/python zestaw/wyszukaj_v3.py skille $Z/wyszukiwanie_v3_A2.json $Z/klucz_v2format_v2.json 2>&1 | grep -E "zapisano|Traceback"
echo "[$(date +%T)] A0"
ZWOLNIJ=0 python3 $Z/odpowiedz_a0.py - skille $Z/odp_A0.json 1 $Z/klucz_v2format_v2.json
echo "[$(date +%T)] A1"
ZWOLNIJ=0 python3 zestaw/odpowiedz_zestaw.py $Z/wyszukiwanie_v2_A1.json skille $Z/odp_A1.json 1 $Z/klucz_v2format_v2.json
echo "[$(date +%T)] A2"
python3 zestaw/odpowiedz_v3s.py $Z/wyszukiwanie_v3_A2.json skille $Z/odp_A2.json 1 $Z/klucz_v2format_v2.json
echo "KONIEC $(date +%T)"
