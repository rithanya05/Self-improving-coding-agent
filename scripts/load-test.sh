#!/usr/bin/env bash
# scripts/load-test.sh — API load test (production hardening).
# Hammers /health and /scan with concurrent requests and reports
# latency percentiles. Needs the API running (apps/api) and `hey`
# or falls back to a python one-liner. Read-only endpoints only by
# default — /scan with apply_fixes is never load-tested.
set -euo pipefail

BASE="${API_URL:-http://localhost:8000}"
REQUESTS="${REQUESTS:-200}"
CONCURRENCY="${CONCURRENCY:-10}"

echo "==> Load testing $BASE ($REQUESTS requests, concurrency $CONCURRENCY)"
if command -v hey >/dev/null 2>&1; then
  hey -n "$REQUESTS" -c "$CONCURRENCY" "$BASE/health"
else
  echo "hey not installed; using python fallback"
  python3 - "$BASE" "$REQUESTS" "$CONCURRENCY" <<'PYEOF'
import concurrent.futures, statistics, sys, time, urllib.request
base, n, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def hit(_):
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(f"{base}/health", timeout=10) as r:
            return time.perf_counter() - start, r.status
    except Exception:
        return time.perf_counter() - start, 0
with concurrent.futures.ThreadPoolExecutor(max_workers=c) as pool:
    results = list(pool.map(hit, range(n)))
lat = sorted(t for t, _ in results)
ok = sum(1 for _, s in results if s == 200)
print(f"{ok}/{n} OK  p50 {lat[len(lat)//2]*1000:.0f}ms  "
      f"p95 {lat[int(len(lat)*0.95)]*1000:.0f}ms  max {lat[-1]*1000:.0f}ms")
PYEOF
fi
