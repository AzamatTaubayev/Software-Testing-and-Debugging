#!/usr/bin/env bash
# Runs the four load levels one after another against a local target.py.
# Usage: ./run_all.sh   (target.py must NOT be running yet; the script starts and stops it)
set -euo pipefail
cd "$(dirname "$0")"
export NO_PROXY="127.0.0.1,localhost" no_proxy="127.0.0.1,localhost"
mkdir -p results

python3 target.py > results/target.log 2>&1 &
TARGET_PID=$!
trap 'kill $TARGET_PID 2>/dev/null || true' EXIT
sleep 1

run() {  # users spawn_rate
  echo "=== $1 users ==="
  locust -f locustfile.py --host http://127.0.0.1:8000 \
         --headless --users "$1" --spawn-rate "$2" --run-time 60s \
         --csv "results/level_$1" --only-summary
  sleep 5   # let the server drain between levels
}

run 30 10
run 80 20
run 100 20
run 130 25
run 200 50
echo "done; target.py stopped"
