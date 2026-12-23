"""Benchmarks for efx4-lab: 8 tables, fixed seeds, exact census where
stated.  Run: python3 -m benchmarks.bench
"""

import itertools
import random
import time
from fractions import Fraction

from efx4.core import (
    binary_instance, census, correlated_instance, cycle_pairs, draft,
    extremal_allocations, find_efx, greedy_welfare, hill_climb_hard,
    identical_instance, is_ef1, is_efx, local_search, random_instance,
    round_robin_orders, sparse_instance,
)


def avg(xs):
    return sum(xs) / len(xs)


def table1_census_by_m():
    print("== 1. Census theo m (dinh gia 0..9, seed co dinh) ==")
    print("m  trials  EFX%    cycle%  EF1%    EF%     best_slack min/avg  EF-exists")
    for m, trials in ((4, 40), (6, 40), (8, 20), (9, 8)):
        rng = random.Random(100 + m)
        fr = {"efx": [], "cycle_efx": [], "ef1": [], "envy_free": []}
        bs = []
        ef_exists = 0
        for _ in range(trials):
            c = census(random_instance(rng, 4, m, 0, 9))
            for k in fr:
                fr[k].append(c[k] / c["total"])
            bs.append(c["best_slack"])
            ef_exists += c["envy_free"] > 0
            assert c["efx"] > 0
        print("%d  %6d  %.4f  %.4f  %.4f  %.4f  %d/%.2f            %d/%d" % (
            m, trials, avg(fr["efx"]), avg(fr["cycle_efx"]),
            avg(fr["ef1"]), avg(fr["envy_free"]), min(bs), avg(bs),
            ef_exists, trials))


def table2_regimes():
    print("\n== 2. Census m=8 theo che do dinh gia (10 instance/che do) ==")
    print("regime      EFX     cycle   EF1      EF     best_slack min/avg  welfare-ratio min/avg")
    regimes = [
        ("binary", lambda r: binary_instance(r, 4, 8)),
        ("ternary", lambda r: random_instance(r, 4, 8, 0, 2)),
        ("0..3", lambda r: random_instance(r, 4, 8, 0, 3)),
        ("0..9", lambda r: random_instance(r, 4, 8, 0, 9)),
        ("0..99", lambda r: random_instance(r, 4, 8, 0, 99)),
        ("identical", lambda r: identical_instance(r, 4, 8, 0, 9)),
        ("correlated", lambda r: correlated_instance(r, 4, 8)),
        ("sparse90", lambda r: sparse_instance(r, 4, 8)),
    ]
    for name, gen in regimes:
        rng = random.Random(7)
        agg = {"efx": 0, "cycle_efx": 0, "ef1": 0, "envy_free": 0}
        bs, ratios = [], []
        for _ in range(10):
            c = census(gen(rng))
            for k in agg:
                agg[k] += c[k]
            bs.append(c["best_slack"])
            if c["max_welfare"]:
                ratios.append(Fraction(c["max_welfare_efx"],
                                       c["max_welfare"]))
        print("%-11s %7.1f %7.1f %8.1f %6.1f  %d/%.2f            %.4f/%.4f" % (
            name, agg["efx"] / 10, agg["cycle_efx"] / 10, agg["ef1"] / 10,
            agg["envy_free"] / 10, min(bs), avg(bs),
            float(min(ratios)), float(avg([float(r) for r in ratios]))))


def table3_cycle_vs_full():
    print("\n== 3. Cycle-EFX so EFX day du (m=8, 12 instance) + cho ngoi ==")
    rng = random.Random(8)
    ratios, shares, diag, gaps = [], [], [], []
    for _ in range(12):
        c = census(random_instance(rng, 4, 8, 0, 9))
        ratios.append(c["cycle_efx"] / c["efx"])
        shares.append(c["cycle_not_full"] / c["cycle_efx"])
        diag.append(c["max_diagonal_envy_in_cycle_efx"])
        gaps.append(c["best_cycle_slack"] - c["best_slack"])
    print("cycle/EFX count ratio avg %.3f | share cycle-not-full avg %.3f"
          % (avg(ratios), avg(shares)))
    print("max diagonal envy inside cycle-EFX allocs avg %.1f max %d"
          % (avg(diag), max(diag)))
    print("best cycle slack - best full slack avg %.2f max %d"
          % (avg(gaps), max(gaps)))
    seatings = []
    for perm in [(0, 1, 2, 3), (0, 1, 3, 2), (0, 2, 1, 3)]:
        pairs = set()
        for k in range(4):
            a, b = perm[k], perm[(k + 1) % 4]
            pairs.add((a, b))
            pairs.add((b, a))
        seatings.append(frozenset(pairs))
    rng = random.Random(9)
    spreads = []
    for _ in range(8):
        vals = random_instance(rng, 4, 7, 0, 9)
        counts = [0, 0, 0]
        for alloc in itertools.product(range(4), repeat=7):
            for k, p in enumerate(seatings):
                counts[k] += is_efx(vals, alloc, p)
        spreads.append(max(counts) / max(1, min(counts)))
    print("seating count spread max/min avg %.3f max %.3f (m=7)"
          % (avg(spreads), max(spreads)))


def table4_heuristics():
    print("\n== 4. Heuristic (60 instance/m, dinh gia 0..9) ==")
    print("m   snake  best-order  greedy-welfare  LS-from-draft  LS-from-random")
    for m in (8, 10, 12, 16):
        rng = random.Random(11)
        snake = best = greedy = ls_d = ls_r = 0
        for _ in range(60):
            vals = random_instance(rng, 4, m, 0, 9)
            a = draft(vals, [0, 1, 2, 3, 3, 2, 1, 0])
            snake += is_efx(vals, a)
            best += any(is_efx(vals, draft(vals, o))
                        for o in round_robin_orders(4))
            greedy += is_efx(vals, greedy_welfare(vals))
            ls_d += is_efx(vals, local_search(vals, a)[0])
            start = tuple(rng.randrange(4) for _ in range(m))
            ls_r += is_efx(vals, local_search(vals, start)[0])
        print("%-3d %d/60   %d/60       %d/60           %d/60          %d/60"
              % (m, snake, best, greedy, ls_d, ls_r))


def table5_bnb():
    print("\n== 5. B&B tim EFX: nut trung binh/max (30 instance/dong) ==")
    for m in (10, 11, 12, 14, 16, 20):
        rng = random.Random(3)
        nodes, ok = [], 0
        for _ in range(30):
            alloc, nd = find_efx(random_instance(rng, 4, m, 0, 9))
            ok += alloc is not None
            nodes.append(nd)
        print("0..9      m=%-3d ok %d/30 nodes avg %.1f max %d"
              % (m, ok, avg(nodes), max(nodes)))
    for name, gen in [
            ("binary", lambda r: binary_instance(r, 4, 12)),
            ("identical", lambda r: identical_instance(r, 4, 12, 0, 99)),
            ("correlated", lambda r: correlated_instance(r, 4, 12)),
            ("sparse90", lambda r: sparse_instance(r, 4, 12))]:
        rng = random.Random(5)
        nodes, ok = [], 0
        for _ in range(30):
            alloc, nd = find_efx(gen(rng))
            ok += alloc is not None
            nodes.append(nd)
        print("%-9s m=12  ok %d/30 nodes avg %.1f max %d"
              % (name, ok, avg(nodes), max(nodes)))


def table6_welfare_nash():
    print("\n== 6. Gia cua cong bang + Nash (m=7, 20 instance, 1..9) ==")
    rng = random.Random(21)
    ratios = []
    nash_all = nash_any = wel_any = 0
    for _ in range(20):
        vals = random_instance(rng, 4, 7, 1, 9)
        c = census(vals)
        ratios.append(Fraction(c["max_welfare_efx"], c["max_welfare"]))
        ext = extremal_allocations(vals)
        nash_all += all(is_efx(vals, a) for a in ext["nash_allocs"])
        nash_any += any(is_efx(vals, a) for a in ext["nash_allocs"])
        wel_any += any(is_efx(vals, a) for a in ext["welfare_allocs"])
        assert all(is_ef1(vals, a) for a in ext["nash_allocs"])
    print("max welfare EFX / unrestricted: min %.4f avg %.4f"
          % (float(min(ratios)), avg([float(r) for r in ratios])))
    print("max-Nash allocs all-EFX %d/20, any-EFX %d/20, all-EF1 20/20"
          % (nash_all, nash_any))
    print("max-welfare allocs any-EFX %d/20" % wel_any)


def table7_hardest():
    print("\n== 7. San instance kho ==")
    rng = random.Random(99)
    counts = []
    for _ in range(30):
        counts.append(census(random_instance(rng, 4, 8, 0, 9))["efx"])
    print("random m=8 EFX count min %d avg %.1f (of 65536)"
          % (min(counts), avg(counts)))
    rng = random.Random(99)
    vals, c, accepted = hill_climb_hard(rng, 4, 7, iters=150)
    print("hill-climb m=7: EFX %d/%d best_slack %d cycle %d accepted %d"
          % (c["efx"], c["total"], c["best_slack"], c["cycle_efx"],
             accepted))
    print("  vals=%s" % (vals,))
    rng = random.Random(123)
    ok = 0
    nodes = []
    for _ in range(100):
        alloc, nd = find_efx(random_instance(rng, 4, 11, 0, 9))
        ok += alloc is not None
        nodes.append(nd)
    print("m=11 (ngoai pham vi <=10): B&B tim thay EFX %d/100, nodes max %d"
          % (ok, max(nodes)))


def table8_edge():
    print("\n== 8. Ca bien ==")
    rng = random.Random(4)
    survive = placed = 0
    before, after = [], []
    for _ in range(10):
        vals = random_instance(rng, 4, 7, 1, 9)
        c1 = census(vals)
        vals2 = tuple(row + (0,) for row in vals)
        c2 = census(vals2)
        before.append(c1["efx"])
        after.append(c2["efx"])
        # placements of the zero good into EFX allocations of vals
        for alloc in itertools.product(range(4), repeat=7):
            if is_efx(vals, alloc):
                for owner in range(4):
                    placed += 1
                    survive += is_efx(vals2, alloc + (owner,))
    print("them mon gia tri 0 cho moi nguoi: EFX count avg %.1f -> %.1f "
          "(x4 neu vo hai)" % (avg(before), avg(after)))
    print("  dat mon 0 vao phan bo EFX giu EFX: %d/%d = %.3f"
          % (survive, placed, survive / placed))
    rng = random.Random(4)
    mixed = []
    for _ in range(10):
        mixed.append(census(random_instance(rng, 4, 7, -5, 9))["efx"])
    print("dinh gia tron dau -5..9 m=7: EFX count min %d avg %.1f"
          % (min(mixed), avg(mixed)))
    t = time.time()
    checked = 0
    for profile in itertools.product(range(3), repeat=7):
        vals = tuple(profile for _ in range(4))
        alloc, _ = find_efx(vals)
        assert alloc is not None and is_efx(vals, alloc)
        checked += 1
    print("identical values {0,1,2} m=7: %d profile, EFX ton tai tat ca "
          "(%.1fs)" % (checked, time.time() - t))
    t = time.time()
    checked = 0
    for combo in itertools.combinations_with_replacement(range(16), 6):
        vals = tuple(tuple(1 if (tp >> i) & 1 else 0 for tp in combo)
                     for i in range(4))
        alloc, _ = find_efx(vals)
        assert alloc is not None and is_efx(vals, alloc)
        checked += 1
    print("binary type-multisets m=6: %d profile, EFX ton tai tat ca "
          "(%.1fs)" % (checked, time.time() - t))


def main():
    start = time.time()
    table1_census_by_m()
    table2_regimes()
    table3_cycle_vs_full()
    table4_heuristics()
    table5_bnb()
    table6_welfare_nash()
    table7_hardest()
    table8_edge()
    print("\ntong thoi gian %.1fs" % (time.time() - start))


if __name__ == "__main__":
    main()
