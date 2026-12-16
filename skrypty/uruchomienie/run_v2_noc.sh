#!/bin/bash
# Noc 15/16.12.2026 (badanie „Skille na Bieliku”, zestaw v2): po ramionach Ollamy – A3 (vLLM FP8, mala konfiguracja), potem bramka
# Basala na odpowiedziach A2. Kolejnosc odwrocona wobec PREREJESTRACJA.md (start Basala zabiera ok. 2,5 GiB swapu, a bramka
# start_vllm_maly.sh wymaga SwapFree >= 5 GiB) – odstepstwo tylko kolejnosci.
cd ~/bielik-vllm; Z=zestaw/v2; L=$Z/noc.log
echo "[$(date +%T)] czekam na koniec Ollamy" >> $L
while ! grep -q "^KONIEC" $Z/run_v2_ollama.log; do
  [ -f ~/bielik32/ALERT ] && { echo "[$(date +%T)] ALERT przy Ollamie - koniec lancucha" >> $L; exit 1; }
  sleep 30
done
curl -s -m 30 127.0.0.1:11434/api/generate -d '{"model":"<UŻYTKOWNIK>/bielik-11b-v3.2-instruct:Q6_K","keep_alive":0}' > /dev/null; sleep 15
grep -E "MemFree|SwapFree|Shmem:" /proc/meminfo >> $L
echo "[$(date +%T)] start vLLM (mala konfiguracja)" >> $L
if bash start_vllm_maly.sh >> $L 2>&1; then
  for i in $(seq 1 90); do curl -s -m 5 127.0.0.1:8012/v1/models | grep -q bielik && break; sleep 10; done
  echo "[$(date +%T)] vLLM gotowy? $(curl -s -m 5 127.0.0.1:8012/v1/models | grep -c bielik)" >> $L
  echo "[$(date +%T)] A3" >> $L
  python3 $Z/petla_a3.py skille $Z/klucz_v2format_v2.json $Z/odp_A3.json >> $L 2>&1
  P=$(cat ~/bielik32/job.pid); kill -TERM -- -$P 2>/dev/null || kill -TERM $P 2>/dev/null; sleep 15; kill -KILL -- -$P 2>/dev/null
  echo "[$(date +%T)] vLLM zatrzymany" >> $L
else
  echo "[$(date +%T)] vLLM ODMOWA STARTU - A3 pominiete" >> $L
fi
touch ~/bielik32/STOP; sleep 2
grep -E "MemFree|SwapFree|Shmem:" /proc/meminfo >> $L
# W nocy nikt nie zwolni swapu (sudo swapoff) - Basal startuje tylko przy SwapFree >= 5 GiB, a jego straznik zabija serwer,
# gdy wolny swap spadlby ponizej 2 GiB (DSWAP = SwapFree na starcie - 2 GiB) albo MemAvailable < 3 GiB.
SF=$(awk '/^SwapFree:/{print $2}' /proc/meminfo)
if [ "$SF" -lt 5242880 ]; then echo "[$(date +%T)] Basal ODMOWA STARTU: SwapFree ${SF} kB < 5 GiB - bramka Basala na rano" >> $L; echo "KONIEC $(date +%T)" >> $L; exit 0; fi
echo "[$(date +%T)] start Basala (SwapFree ${SF} kB, prog swapu 2 GiB)" >> $L
rm -f ~/basal3/STOP ~/basal3/ALERT ~/basal3/basal.pid
(cd ~/basal3 && DSWAP=$((SF - 2097152)) MINAVAIL=3145728 setsid nohup ./straz.sh > /dev/null 2>&1 < /dev/null &)
sleep 1; (cd ~/basal3 && setsid nohup ./start3.sh > serwer_noc.log 2>&1 < /dev/null &)
for i in $(seq 1 90); do curl -s -m 5 127.0.0.1:8091/health | grep -q '"ok"' && break; sleep 10; done
echo "[$(date +%T)] Basal gotowy? $(curl -s -m 5 127.0.0.1:8091/health)" >> $L
python3 $Z/brama_basal.py $Z/zestaw_v2.json $Z/wyszukiwanie_v3_A2.json $Z/odp_A2.json $Z/brama_basal_A2.json >> $L 2>&1
kill -TERM $(cat ~/basal3/basal.pid) 2>/dev/null; sleep 6; kill -KILL $(cat ~/basal3/basal.pid) 2>/dev/null; touch ~/basal3/STOP
grep -E "MemFree|SwapFree|Shmem:" /proc/meminfo >> $L
echo "KONIEC $(date +%T)" >> $L
