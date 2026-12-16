# 16.12.2026 (WW: „ty to zrob”): zajmuje na chwile N GB zwyklej pamieci (strony zapisane), zeby jadro zwolnilo pamiec
# podreczna plikow; po wyjsciu procesu MemFree rosnie. Bez sudo, bez drop_caches. Konczy sie, gdy MemAvailable < 8 GiB.
import sys, time
N = int(sys.argv[1]); bloki = []
def avail():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable:"): return int(l.split()[1]) // 1048576
for i in range(N):
    if avail() < 8: print("przerwane, MemAvailable < 8 GiB"); break
    bloki.append(b"\x01" * (1 << 30))
print("zajete GB:", len(bloki)); time.sleep(2)
