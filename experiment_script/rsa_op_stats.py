#!/usr/bin/env python3
"""
Count how many times each RSA operation (square / multiply / reduce) appears in a
Flush+Reload trace from FR-gnupg-1.4.13, and print a short stat.

Run from ~/sss-a2:
    python3 experiment_script/rsa_op_stats.py                 # defaults to results/fr-trace.txt
    python3 experiment_script/rsa_op_stats.py results/fr-trace-1.4.14.txt
"""
import sys

THRESH = 220   # cross-core hit threshold in cycles (reload < 220 = cache hit)

# trace columns are reload times for: multiply, square, reduce (the monitor[] order)
path = sys.argv[1] if len(sys.argv) > 1 else "results/fr-trace.txt"

rows = []
with open(path) as f:
    for line in f:
        p = line.split()
        if len(p) >= 3:
            rows.append((int(p[0]), int(p[1]), int(p[2])))   # multiply, square, reduce


def edges(col):
    # one operation spans several slots; count rising edges (miss -> hit) = occurrences
    hit = [r[col] < THRESH for r in rows]
    return sum(1 for i in range(1, len(hit)) if hit[i] and not hit[i - 1])


mul, sq, red = edges(0), edges(1), edges(2)

print(f"trace                 : {path}")
print(f"slots                 : {len(rows)}")
print(f"hit threshold         : {THRESH} cycles")
print("operation counts (occurrences):")
print(f"  square   : {sq}")
print(f"  multiply : {mul}")
print(f"  reduce   : {red}")
print(f"  multiply/square ratio : {mul / sq:.3f}" if sq else "  multiply/square ratio : n/a")
print(f"  reduce/square   ratio : {red / sq:.3f}" if sq else "  reduce/square   ratio : n/a")
print(f"total operations observed : {sq + mul + red}")
