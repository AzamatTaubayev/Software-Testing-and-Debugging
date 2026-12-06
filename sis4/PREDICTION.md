# Prediction (written before any load test was run)

Written on 6 December 2026, before the first Locust run. Committed on its own, before the results, so the git history shows the order.

## Inputs

- `WORKERS = 8`; processing time: `GET /items` 0.04 s, `GET /items/[id]` 0.06 s, `GET /items/search` 0.25 s
- Workload mix: 60% / 30% / 10%; think time `between(0.5, 1.5)`, so 1.0 s on average

## Little's Law (L = λ × W)

**Weighted service time:** W = 0.6 × 0.04 + 0.3 × 0.06 + 0.1 × 0.25 = **0.067 s**

**Server capacity:** λ_max = WORKERS / W = 8 / 0.067 = **≈ 119 req/s**

**Per user:** 1 / (think time + response time) = 1 / (1.0 + 0.067) = **≈ 0.94 req/s**

**Users at the knee:** 119 / 0.94 = **≈ 127 users**

## What I expect at each level

| Users | Offered load (N × 0.94) | Expected throughput | Expected behaviour |
|---|---|---|---|
| 30 | ≈ 28 req/s | ≈ 28 req/s | well below the knee; no queueing |
| 80 | ≈ 75 req/s | ≈ 75 req/s | below the knee; little queueing |
| 130 | ≈ 122 req/s | ≈ 119 req/s (capped) | at the knee; throughput stops following the user count |
| 200 | ≈ 187 req/s | ≈ 119 req/s (flat) | overloaded; requests wait in a queue for a worker |

**Latency below the knee:** the median request is a `GET /items`, so p50 ≈ 40–45 ms. But 10% of all requests are searches at 250 ms, so **p95 and p99 of the aggregated mix will be at least ≈ 250 ms even with no load at all**: the slowest 10% of requests are the searches.

**Latency at 200 users:** the system is closed-loop (each user waits for its answer). At saturation the response time follows from N = X × (Z + R): R = 200 / 119 − 1.0 ≈ **0.68 s on average**. So I expect p50 of several hundred ms and p95/p99 far above it.

## The requirement will fail on p95, by design

The requirement asks for p95 under 150 ms on the mixed workload. With 10% of requests that take 250 ms by themselves, the aggregated p95 cannot be under 250 ms. **I predict the requirement fails on p95 and p99 at every load level, including 30 users**, while the error rate stays at 0%. This is not a capacity problem; it is how the requirement was written (one p95 for operations with very different costs).

## Why the measured capacity may be below 119 req/s

- Locust and `target.py` run on the same 2-vCPU machine and compete for CPU.
- HTTP parsing, JSON encoding and thread switching add a few ms to every request on top of `time.sleep`.
- `ThreadingHTTPServer` starts a thread per connection; the Python GIL serialises the non-sleeping parts.
