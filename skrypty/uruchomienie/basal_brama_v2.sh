#!/bin/bash
# 16.12.2026 rano (po swapoff WW): bramka Basala na odpowiedziach A2 (K30, H4a), wydzielona z run_v2_noc.sh.
# Start tylko przy SwapFree >= 5 GiB; straznik zabija Basala, gdy wolny swap spadlby ponizej 2 GiB albo MemAvailable < 3 GiB.
cd ~/bielik-vllm; Z=zestaw/v2; L=$Z/basal_rano.log
SF=$(awk '/^SwapFree:/{print $2}' /proc/meminfo)
if [ "$SF" -lt 5242880 ]; then echo "[$(date +%T)] ODMOWA STARTU: SwapFree ${SF} kB" >> $L; exit 3; fi
grep -E "MemFree|MemAvailable|SwapFree|Shmem:" /proc/meminfo >> $L
echo "[$(date +%T)] start Basala (SwapFree ${SF} kB, prog swapu 2 GiB)" >> $L
rm -f ~/basal3/STOP ~/basal3/ALERT ~/basal3/basal.pid
(cd ~/basal3 && DSWAP=$((SF - 2097152)) MINAVAIL=3145728 setsid nohup ./straz.sh > /dev/null 2>&1 < /dev/null &)
sleep 1; (cd ~/basal3 && setsid nohup ./start3.sh > serwer_rano.log 2>&1 < /dev/null &)
for i in $(seq 1 90); do
  [ -f ~/basal3/ALERT ] && { echo "[$(date +%T)] ALERT straznika przy starcie - koniec" >> $L; echo "KONIEC $(date +%T)" >> $L; exit 1; }
  curl -s -m 5 127.0.0.1:8091/health | grep -q '"ok"' && break; sleep 10
done
echo "[$(date +%T)] Basal gotowy? $(curl -s -m 5 127.0.0.1:8091/health)" >> $L
grep -E "MemAvailable|SwapFree" /proc/meminfo >> $L
python3 $Z/brama_basal.py $Z/zestaw_v2.json $Z/wyszukiwanie_v3_A2.json $Z/odp_A2.json $Z/brama_basal_A2.json >> $L 2>&1
kill -TERM $(cat ~/basal3/basal.pid) 2>/dev/null; sleep 6; kill -KILL $(cat ~/basal3/basal.pid) 2>/dev/null; touch ~/basal3/STOP
grep -E "MemFree|SwapFree|Shmem:" /proc/meminfo >> $L
echo "KONIEC $(date +%T)" >> $L
