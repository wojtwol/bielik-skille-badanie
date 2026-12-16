#!/bin/bash
# Start vLLM z Bielikiem 11B v3.2 FP8 w MALEJ konfiguracji (15.12.2026, WW: „Dzialaj teraz”):
# --enforce-eager (bez grafow CUDA), KV na sztywno 4,5 GiB (ok. 23 tys. tok.), okno 22528, limit 0,15 tylko dla kontroli startu.
# Slad: wagi ok. 14 GiB MemFree + KV 4,5 GiB + reszta ok. 1 GiB → bramka MemFree >= 22 GiB, SwapFree >= 5 GiB.
# Uruchamiac ze straznikiem ~/bielik32/watch4.sh (hamulec wzgledny). PID grupy → ~/bielik32/job.pid.
set -u
MIN_FREE_KB=${MIN_FREE_KB:-23068672}; MIN_SWAP_KB=${MIN_SWAP_KB:-5242880}
MF=$(awk '/^MemFree:/{print $2}' /proc/meminfo); SF=$(awk '/^SwapFree:/{print $2}' /proc/meminfo)
if [ "$MF" -lt "$MIN_FREE_KB" ] || [ "$SF" -lt "$MIN_SWAP_KB" ]; then
  echo "ODMOWA STARTU: MemFree ${MF} kB (min ${MIN_FREE_KB}), SwapFree ${SF} kB (min ${MIN_SWAP_KB})"; exit 3
fi
B=$HOME/bielik-vllm; M=$HOME/models/Bielik-11B-v3.2-Instruct-FP8-Dynamic
export PATH=$HOME/jev-lokalny/.venv/bin:$PATH VLLM_USE_FLASHINFER_SAMPLER=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
setsid vllm serve "$M" --served-model-name bielik-v3.2-fp8 \
  --host 127.0.0.1 --port 8012 --max-model-len 22528 --max-num-seqs 2 --gpu-memory-utilization 0.15 \
  --kv-cache-memory-bytes 4831838208 --enforce-eager \
  --enable-auto-tool-choice --tool-parser-plugin "$B/bielik_vllm_tool_parser.py" --tool-call-parser bielik \
  --reasoning-parser-plugin "$B/bielik_vllm_reasoning_parser.py" --reasoning-parser bielik \
  --exclude-tools-when-tool-choice-none \
  > "$B/vllm_maly.log" 2>&1 < /dev/null &
echo $! > $HOME/bielik32/job.pid
echo "vLLM PID $(cat $HOME/bielik32/job.pid) (MemFree ${MF} kB, SwapFree ${SF} kB), log $B/vllm_maly.log"
