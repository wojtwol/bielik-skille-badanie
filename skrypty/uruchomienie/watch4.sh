#!/bin/bash
# Straznik pamieci v4 (15.12.2026, po alarmie 10:27): pomiar co 0,5 s do ~/bielik32/watch.log.
# Alarm, gdy SwapFree spadnie o DSWAP kB ponizej wartosci ze startu straznika ALBO Shmem o > 1 GiB ponizej stalej SHM0.
# Przy alarmie: SIGTERM dla grupy procesow z job.pid, po 3 s SIGKILL (wylacznie moje procesy, po PID, bez pkill -f),
# zwolnienie modeli Bielika w Ollamie, plik ALERT, koniec.
D=$HOME/bielik32
LOG=$D/watch.log
DSWAP=${DSWAP:-524288}
SHM0=${SHM0:?podaj stala baze Shmem w kB}
SWAP0=$(awk '/^SwapFree:/{print $2}' /proc/meminfo)
echo "$(date +%T) START v4 swap0_kB=$SWAP0 dswap_kB=$DSWAP shmem0_kB=$SHM0" >> "$LOG"
while [ ! -f "$D/STOP" ]; do
  read -r mf ma sf sh < <(awk '/^MemFree:/{a=$2}/^MemAvailable:/{b=$2}/^SwapFree:/{c=$2}/^Shmem:/{d=$2}END{print a,b,c,d}' /proc/meminfo)
  echo "$(date +%T.%N | cut -c1-10) $mf $ma $sf $sh" >> "$LOG"
  if [ "$sf" -lt $((SWAP0 - DSWAP)) ] || [ $((SHM0 - sh)) -gt 1048576 ]; then
    echo "$(date +%T) ALERT swapfree=$sf (start $SWAP0) shmem=$sh" >> "$LOG"
    if [ -f "$D/job.pid" ]; then
      J=$(cat "$D/job.pid")
      kill -TERM -- "-$J" 2>/dev/null || kill -TERM "$J" 2>/dev/null
      sleep 3
      kill -KILL -- "-$J" 2>/dev/null
      echo "$(date +%T) grupa $J: TERM, po 3 s KILL" >> "$LOG"
    fi
    for m in $(curl -s --max-time 5 http://127.0.0.1:11434/api/ps | python3 -c 'import json,sys; [print(x["name"]) for x in json.load(sys.stdin).get("models",[]) if "bielik" in x["name"].lower()]'); do
      curl -s --max-time 20 http://127.0.0.1:11434/api/generate -d "{\"model\":\"$m\",\"keep_alive\":0}" >> "$LOG"
    done
    touch "$D/ALERT"
    break
  fi
  sleep 0.5
done
echo "$(date +%T) KONIEC" >> "$LOG"
