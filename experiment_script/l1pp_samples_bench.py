#!/usr/bin/env python3
"""
Run Mastik's ST-L1PP-AES at several sample counts on one CPU core, count how many
AES key nibbles it recovers, and save the per-run results and a chart into the
results/ folder, named by the core: results/core<cpu>.csv and results/core<cpu>.png.

Run from ~/sss-a2:
    python3 experiment_script/l1pp_samples_bench.py          # defaults to core 2 (a P-core)
    python3 experiment_script/l1pp_samples_bench.py 20       # an E-core, for the P/E comparison
"""
import csv
import os
import re
import statistics
import subprocess
import sys
import time

# ---- fixed settings (edit here if you ever need to) ----
# paths are resolved relative to this script (it lives in ~/sss-a2/experiment_script/)
_HERE = os.path.dirname(os.path.abspath(__file__))
BINARY = os.path.normpath(os.path.join(_HERE, "..", "Mastik", "demo", "ST-L1PP-AES"))
KEY = "2b7e151628aed2a6abf7158809cf4f3c"            # the demo's hard-coded FIPS-197 test key
SAMPLES = [20000, 50000, 100000, 200000, 500000]
RUNS = 20
RESULTS_DIR = os.path.normpath(os.path.join(_HERE, "..", "results"))

GUESS_RE = re.compile(r"Key byte\s+(\d+)\s+Guess:([0-9a-fA-F])")


def main():
    cpu = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    truth = [b >> 4 for b in bytes.fromhex(KEY)]      # attack recovers the high nibble of each byte
    n = len(truth)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    csv_path = os.path.join(RESULTS_DIR, f"core{cpu}.csv")
    png_path = os.path.join(RESULTS_DIR, f"core{cpu}.png")

    rows = []
    for run in range(1, RUNS + 1):
        for s in SAMPLES:
            cmd = ["taskset", "-c", str(cpu), BINARY, "-a", "-s", str(s)]
            start = time.perf_counter()
            out = subprocess.run(cmd, capture_output=True, text=True).stdout
            secs = time.perf_counter() - start
            guesses = {int(m.group(1)): int(m.group(2), 16) for m in GUESS_RE.finditer(out)}
            wrong = [i for i in range(n) if guesses.get(i) != truth[i]]
            correct = n - len(wrong)
            print(f"core {cpu}  run {run}/{RUNS}  samples={s}: {correct}/{n} correct, {secs:.1f}s")
            rows.append({
                "samples": s,
                "run": run,
                "correct": correct,
                "wrong_bytes": " ".join(map(str, wrong)),
                "guesses": "".join(f"{guesses[i]:x}" if i in guesses else "?" for i in range(n)),
                "seconds": round(secs, 2),
            })

    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    # summary table
    print(f"\nTrue high nibbles: {''.join(f'{x:x}' for x in truth)}")
    print(f"{'samples':>8} | {'mean':>5} | {'min':>3} | {'max':>3} | {'all 16':>6} | {'time(s)':>7}")
    print("-" * 48)
    summary = []
    for s in SAMPLES:
        cs = [r["correct"] for r in rows if r["samples"] == s]
        ts = [r["seconds"] for r in rows if r["samples"] == s]
        full = sum(c == n for c in cs)
        summary.append((s, statistics.mean(cs), min(cs), max(cs), full, len(cs), statistics.mean(ts)))
        print(f"{s:>8} | {statistics.mean(cs):>5.1f} | {min(cs):>3} | {max(cs):>3} | "
              f"{full:>2}/{len(cs):<3} | {statistics.mean(ts):>7.1f}")
    print(f"\nResults saved to {csv_path}")

    # chart
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; skipping plot (pip install matplotlib)")
        return
    xs = [f"{r[0] // 1000}K" for r in summary]
    means = [r[1] for r in summary]
    lo = [r[1] - r[2] for r in summary]
    hi = [r[3] - r[1] for r in summary]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.errorbar(xs, means, yerr=[lo, hi], fmt="o-", capsize=4)
    ax.set_ylim(0, n + 0.5)
    ax.set_xlabel("Samples")
    ax.set_ylabel(f"Key bytes correct (of {n})")
    ax.set_title(f"AES L1 Prime+Probe on core {cpu} (mean of {RUNS} runs, bars = min/max)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(png_path, dpi=200)
    print(f"Plot saved to {png_path}")


if __name__ == "__main__":
    main()
