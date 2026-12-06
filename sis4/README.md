# SIS 4: Simple performance test

Software Testing and Debugging, KBTU 2026 · Taubayev Azamat, ID 26MD0347

A load test of a small local server, run with Locust at five load levels. Everything runs on `127.0.0.1`: the target is my own process, never a public site.

| File | What it is |
|---|---|
| [`target.py`](target.py) | The server under test (my changed version of the Week 12 target) |
| [`locustfile.py`](locustfile.py) | The workload model |
| [`run_all.sh`](run_all.sh) | Starts the target, runs all load levels, stops the target |
| [`PREDICTION.md`](PREDICTION.md) | The prediction, written and committed **before** the first run |
| [`results/`](results/) | Raw Locust CSV files for every level (`level_<users>_stats.csv`, `_stats_history.csv`) |
| [`AI_USAGE.md`](AI_USAGE.md) | AI appendix |

---

## 1. Target and environment

**Target:** `target.py`, a `ThreadingHTTPServer` on `127.0.0.1:8000` with a `threading.Semaphore` as its worker pool. Changes from the Week 12 practice target:

| | Week 12 target | My target |
|---|---|---|
| Workers (semaphore) | 5 | **8** |
| `GET /items` | 0.05 s | **0.04 s** (fast list) |
| `GET /items/<id>` | 0.05 s | **0.06 s** (detail) |
| `GET /items/search` | — | **0.25 s** (new, deliberately slow) |

All three endpoints share the same 8 workers, so a slow search holds a worker that a fast request could have used. Every endpoint returns JSON with status 200; unknown paths return 404 without taking a worker.

**Data volume:** 100 items generated in memory at start-up; responses are small JSON documents (a list of 20 items, one item, or 5 search results). No database, no disk.

**Environment of the recorded run:**

| | |
|---|---|
| Machine | Linux container in Anthropic's cloud sandbox, used by the AI assistant (see AI_USAGE.md): 2 vCPU Intel Xeon @ 2.10 GHz, 7.8 GiB RAM |
| OS | Ubuntu 24.04.5 LTS, kernel 6.18 |
| Python / Locust | Python 3.13.18 / Locust 2.48.0 |
| Load generator | Locust on the **same machine** as the target (one Locust process, no workers) |
| Date | 6 December 2026, 21:21–21:26 (+05:00) for 30/80/130/200 users in one sequence; the 100-user level was run right after, separately |
| Duration | 60 s per level, including the ramp-up; 5 s pause between levels |

**How to run it yourself:**

```bash
cd sis4
python3 -m pip install -r requirements.txt
./run_all.sh            # starts target.py, runs 30/80/100/130/200 users, stops target.py
```

Or one level by hand, with the target in another terminal (`python3 target.py`):

```bash
locust -f locustfile.py --host http://127.0.0.1:8000 \
       --headless --users 130 --spawn-rate 25 --run-time 60s --csv results/level_130
```

Results on another machine will differ (especially on one with more cores); record your machine next to your numbers.

## 2. Workload model

| Operation | Locust name | Weight | Share | Server time |
|---|---|---|---|---|
| List items | `GET /items` | 6 | 60% | 0.04 s |
| View one item | `GET /items/[id]` | 3 | 30% | 0.06 s |
| Search | `GET /items/search` | 1 | 10% | 0.25 s |

Think time: `between(0.5, 1.5)`, 1.0 s on average.

**Where the mix comes from:** I assumed it; I have no analytics for this system. It is a synthetic model of a read-heavy catalogue: people mostly browse lists, open some items, and search rarely, but a search is the most expensive operation.

## 3. Performance requirement

> With **100 concurrent users** on **the mixed catalogue workload (60% `GET /items`, 30% `GET /items/[id]`, 10% `GET /items/search`)**: p95 under **150 ms**, p99 under **350 ms**, error rate under **0.1%**, sustained for **60 seconds**, on **a local machine (127.0.0.1, 8 semaphore workers, the 2-vCPU environment above)** with **an in-memory catalogue of 100 items**.

**Verdict (100-user level):** p95 = 250 ms → **fails**; p99 = 340 ms → passes; error rate 0% → passes. See section 6 for why p95 cannot pass with this mix.

## 4. Load test setup

Headless Locust, one run per level, 60 s each, CSV output:

| Level | Users | Spawn rate | Ramp-up | Position (predicted) |
|---|---|---|---|---|
| 1 | 30 | 10/s | 3 s | well below the knee |
| 2 | 80 | 20/s | 4 s | below the knee |
| 3 | 100 | 20/s | 5 s | requirement level, below the knee |
| 4 | 130 | 25/s | 5 s | at the knee |
| 5 | 200 | 50/s | 4 s | above the knee |

The exact commands are in `run_all.sh`.

## 5. Results

All values are the **Aggregated** row of each `results/level_<users>_stats.csv`, copied as they are (no averaging across runs, no means instead of percentiles). Throughput is Locust's `Requests/s` (request count ÷ run time, ramp-up included). Offered load is what the users would send if the server answered instantly: users × 0.94 req/s.

| Users | Offered load (req/s) | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | Requests |
|---|---|---|---|---|---|---|---|
| 30 | 28.1 | 27.8 | 42 | 250 | 250 | 0% | 1 670 |
| 80 | 75.0 | 72.9 | 43 | 250 | 330 | 0% | 4 373 |
| 100 | 93.7 | 88.9 | 62 | 250 | 340 | 0% | 5 334 |
| 130 | 121.8 | 110.1 | 100 | 330 | 510 | 0% | 6 607 |
| 200 | 187.4 | 113.6 | 550 | 890 | 2 100 | 0% | 6 821 |

For reference only, the mean beside the percentiles (CSV column `Average Response Time`): 72, 80, 94, 143 and 664 ms for 30, 80, 100, 130 and 200 users. The mean hides the shape: at 30 users it is 72 ms while p50 is 42 ms and p95 is 250 ms.

**Per endpoint** (same CSV files, endpoint rows):

| Users | `GET /items` p50 / p95 / p99 | `GET /items/[id]` p50 / p95 / p99 | `GET /items/search` p50 / p95 / p99 |
|---|---|---|---|
| 30 | 42 / 44 / 49 | 62 / 64 / 94 | 251 / 251 / 260 |
| 80 | 42 / 61 / 210 | 62 / 83 / 190 | 251 / 290 / 1 300 |
| 100 | 42 / 110 / 190 | 62 / 130 / 260 | 251 / 320 / 440 |
| 130 | 84 / 260 / 440 | 100 / 280 / 390 | 290 / 480 / 1 300 |
| 200 | 530 / 780 / 1 600 | 550 / 870 / 2 300 | 730 / 960 / 2 100 |

**What the endpoint rows show:** at 30 users the fast endpoints have p95 of 44 and 64 ms, but the aggregated p95 is 250 ms: that number *is* the search endpoint. Searches are 10% of all requests, so everything from the 90th percentile up is a search. As load grows, the slow searches hold workers longer, and the fast endpoints queue behind them: the p95 of `GET /items` goes 44 → 61 → 110 → 260 ms between 30 and 130 users, while its own work is still 40 ms.

**Outliers:** every level has a maximum near or above 1 s (1.1 s at 30 users, 1.5 s at 80, 2.5 s at 100, 1.6 s at 130, 56.7 s at 200 users) even when p99 is low. These are not counted as errors (0 failures at every level). See section 7 for the likely cause.

## 6. Prediction vs. actual

The prediction in [`PREDICTION.md`](PREDICTION.md) was committed before the first run (commit `b7bbd35`, 21:21:38; the first run started at 21:21:42).

| | Predicted | Measured | |
|---|---|---|---|
| Server capacity | 119 req/s | plateau at 110–114 req/s (130 and 200 users) | 4–8% lower |
| Per user, low load | 0.94 req/s | 27.8 / 30 = 0.93 req/s | matches |
| Knee | ≈ 127 users | between 100 and 130 users | matches |
| Mean response at 200 users | 200 / 119 − 1.0 ≈ 0.68 s | 664 ms (CSV mean) | matches |
| p50 below the knee | 40–45 ms | 42–43 ms (30 and 80 users) | matches |
| p95 at every level | ≥ 250 ms, requirement fails | 250 ms at 30/80/100 users | matches |
| p99 | "fails at every level" | 250, 330, 340 ms at 30/80/100 users: **under 350 ms, passes** | **wrong** |
| Error rate | 0% | 0% | matches |

**Where I was wrong, and why:**

1. **p99.** I reasoned "the slowest 10% are searches, so p99 ≥ 250 ms, so p99 fails". But the p99 limit is 350 ms, not 250 ms: being at least 250 ms does not mean being over 350 ms. Below the knee a search takes 251–260 ms, which is under the limit. I mixed up "at least the search time" with "over the limit". p99 only crossed 350 ms at 130 users (510 ms).
2. **Capacity 4–8% lower than 119 req/s.** Three reasons, in order of size:
   - **Overhead per request.** The endpoint medians are 42, 62 and 251 ms, not 40, 60 and 250: about 2 ms of HTTP parsing, JSON encoding and thread switching per request, inside the worker. With those times, W = 0.6 × 0.042 + 0.3 × 0.062 + 0.1 × 0.251 = 0.069 s, and 8 / 0.069 = **116 req/s**.
   - **Ramp-up inside the 60 s window.** Locust's `Requests/s` divides by the whole run, including the 4–5 s while users were still starting. That lowers the reported rate by a few percent.
   - **Same machine.** Locust and the server share 2 vCPUs. Locust needs a lot of CPU at 100+ users, and every bit of CPU it takes is not available to the server's threads.
3. **The knee is soft, not sharp.** The prediction treated capacity as a wall. In the data, users already queue before 119 req/s: per-user throughput drops from 0.93 (30 users) to 0.89 (100) and 0.85 (130), because mixing 40 ms and 250 ms requests makes the waiting time uneven.

## 7. Conclusion

**The knee is at about 120–130 users (≈ 110–114 req/s on this machine).** Up to 100 users, throughput follows the user count (27.8 → 72.9 → 88.9 req/s) and p50 stays at 42–62 ms. From 130 to 200 users, users grow by 54% but throughput grows by 3% (110.1 → 113.6 req/s), while p50 jumps from 100 to 550 ms and p99 from 510 ms to 2.1 s. That is the saturated 8-worker pool.

**The requirement fails on p95 at 100 users, but not because of capacity.** p95 = 250 ms is the search endpoint's own processing time, so the aggregated p95 can never be under 250 ms with this mix. The fix is to the requirement as much as to the system: give each operation its own limit (for example p95 < 100 ms for list and detail, p95 < 400 ms for search).

**What I would investigate next in a real system:**

1. **Isolate the slow operation.** Give search its own worker pool (or a separate service / async I/O), so 250 ms searches cannot hold the workers that 40 ms list requests need. Then re-test and compare the `GET /items` p95 at 130 users (currently 260 ms).
2. **Find the source of the ~1 s and 28–57 s outliers.** My hypothesis, not yet verified: `ThreadingHTTPServer` keeps the default listen backlog of 5 (`request_queue_size`). When Locust opens 20–50 new connections per second during ramp-up, the backlog overflows and the kernel drops SYNs, which are retried after 1 s, 3 s, 7 s… That fits maxima of ≈ 1.1 s at low load. Next step: raise `request_queue_size`, rerun, and check whether the maxima disappear. The extreme 56.7 s at 200 users may also come from `threading.Semaphore` not being FIFO, so a waiting request can be overtaken many times.
3. **Cache search results** for repeated queries, and profile what the 0.25 s actually consists of before optimising it.
4. **Run the load generator on a separate machine.** Here Locust and the target shared 2 vCPUs; on separate machines the capacity number would be cleaner.
