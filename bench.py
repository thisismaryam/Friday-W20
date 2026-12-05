import os
import time
import statistics
from friday.brain import ask

QUESTIONS = [
    "What is 2+2?", "Name the capital of France.", "What color is the sky?",
    "How many days in a week?", "What is the opposite of hot?",
    "Write a python loop to print 1 to 5.", "What is 10 * 5?",
    "Who wrote Romeo and Juliet?", "What is the boiling point of water?",
    "What is 100 / 4?",  "What is the square root of 81?", "Translate 'hello' to Spanish",
]


def run_benchmark(mode_name: str):
    print(f"\n--- Benchmarking {mode_name.upper()} ---")

    # 1. Warm-up (drop the first result)
    print("Warm-up...")
    try:
        ask([{"role": "user", "content": "warmup"}])
    except Exception as e:
        print(f"Skipping {mode_name}: {e}")
        return None

    times = []

    # 2. Timed runs
    for i, q in enumerate(QUESTIONS, 1):
        print(f"Q{i}/20...", end="", flush=True)
        start = time.perf_counter()
        try:
            reply = ask([{"role": "user", "content": q}])
            end = time.perf_counter()
            elapsed = end - start

            # Rough estimate: tokens = words * 1.3
            tokens = len(reply.split()) * 1.3
            tok_per_sec = tokens / elapsed

            times.append({
                "elapsed": elapsed,
                "tok_per_sec": tok_per_sec,
                "tokens": tokens
            })
            print(f" {elapsed:.2f}s, {tok_per_sec:.1f} tok/s")
        except Exception as e:
            print(f" FAILED: {e}")
            times.append({"elapsed": 30.0, "tok_per_sec": 0, "tokens": 0})

    # 3. Medians
    med_time = statistics.median([t["elapsed"] for t in times])
    med_tok_sec = statistics.median([t["tok_per_sec"] for t in times])

    print(f"\n{mode_name.upper()} RESULTS (n=20):")
    print(f"Median Time-to-First-Word (approx): {med_time:.2f}s")
    print(f"Median Tokens Per Second: {med_tok_sec:.1f} tok/s")
    return med_time, med_tok_sec


if __name__ == "__main__":
    # Run Local (Private Mode)
    os.environ["FRIDAY_PRIVATE"] = "1"
    local_res = run_benchmark("local")

    # Run Cloud (Normal Mode) - requires CLOUD_API_KEY in env
    os.environ["FRIDAY_PRIVATE"] = "0"
    # Note: you'll need to set CLOUD_API_KEY in your terminal before running this
    cloud_res = run_benchmark("cloud")
