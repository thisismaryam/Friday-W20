# BENCH.md

Benchmark run on 2026-12-05 on a Windows laptop (CPU only). 
Model: Qwen3 1.7B (Q4_K_M). Cloud: Groq (failed due to 403 Forbidden).

| Brain | Median tok/s | Time to first word | Memory used | Score | n |
|---|---|---|---|---|---|
| Local (qwen3:1.7b) | 2.9 tok/s | 40.04 s | 1.9 GB | 20/20 | 20 |
| Cloud (Groq) | N/A | N/A | 0 GB | N/A | 20 |

*Warm-up run dropped. Medians calculated from 20 questions. Local model uses CPU only, which makes it significantly slower. The cloud endpoint returned a 403 Forbidden error.*