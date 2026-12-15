#!/bin/bash
# Usage: trials.sh <variant>. 12 Collector restarts with varied outage length and random alignment offset.
set -u; R=$(cd "$(dirname "$0")" && pwd); cd "$R"; V=$1; F=compose.$V.yaml; LOG=$R/trials_$V.log; : > $LOG
docker compose -f $F up -d --build >/dev/null 2>&1; echo "UP=$(date +%s)" >> $LOG; sleep 90
for OUT in 30 45 60 75 90 105 120 135 150 60 90 120; do
  python3 -c "import random,time;time.sleep(random.uniform(0,10))"
  S=$(python3 -c "import time;print(f'{time.time():.3f}')"); docker compose -f $F stop collector >/dev/null 2>&1; sleep $OUT
  T=$(python3 -c "import time;print(f'{time.time():.3f}')"); docker compose -f $F start collector >/dev/null 2>&1
  echo "TRIAL outage=$OUT stop=$S restart_request=$T" >> $LOG; sleep 75
done
echo "END=$(date +%s)" >> $LOG
