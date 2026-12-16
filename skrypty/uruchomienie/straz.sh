#!/bin/bash
# Straznik startu basala (15.12 po swapoff/swapon WW): pid z ~/basal3/basal.pid (zapisuje go sam serwer przed exec).
# Zatrzymuje serwer, gdy SwapFree spadnie o > DSWAP kB od startu straznika albo MemAvailable < MINAVAIL kB.
D=~/basal3; DSWAP=${DSWAP:-4194304}; MINAVAIL=${MINAVAIL:-6291456}
S0=$(awk "/^SwapFree:/{print \$2}" /proc/meminfo); echo "$(date +%T) START swap0=$S0 dswap=$DSWAP minavail=$MINAVAIL" >> $D/straz.log
while [ ! -f $D/STOP ]; do
  P=$(cat $D/basal.pid 2>/dev/null)
  read -r sf ma < <(awk "/^SwapFree:/{a=\$2}/^MemAvailable:/{b=\$2}END{print a,b}" /proc/meminfo)
  if [ -n "$P" ] && kill -0 $P 2>/dev/null && { [ "$sf" -lt $((S0 - DSWAP)) ] || [ "$ma" -lt $MINAVAIL ]; }; then
    echo "$(date +%T) ALERT swapfree=$sf memavail=$ma -> TERM $P" >> $D/straz.log
    kill -TERM $P; sleep 5; kill -0 $P 2>/dev/null && kill -KILL $P && echo "$(date +%T) KILL $P" >> $D/straz.log
    touch $D/ALERT; break
  fi
  sleep 0.5
done
echo "$(date +%T) KONIEC" >> $D/straz.log
