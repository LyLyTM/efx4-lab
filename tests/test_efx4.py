import itertools
import random
import unittest
from fractions import Fraction

from efx4.core import (
    alloc_from_bundles, binary_instance, bundles_from_alloc, census,
    correlated_instance, cycle_pairs, draft, extremal_allocations,
    find_efx, greedy_welfare, hill_climb_hard, identical_instance,
    is_cycle_efx, is_ef1, is_efx, is_envy_free, local_search,
    min_slack, nash_welfare, own_values, pair_slack, random_instance,
    round_robin_orders, slacks, sparse_instance, total_deficit,
    violations, welfare,
)


def brute_counts(vals):
    """Independent oracle: direct definition over all allocations."""
    n, m = len(vals), len(vals[0])
    out = {"efx": 0, "cycle_efx": 0, "ef1": 0, "envy_free": 0,
           "best_slack": None}
    for alloc in itertools.product(range(n), repeat=m):
        bundles = bundles_from_alloc(alloc, n)
        ok = {"efx": True, "cycle_efx": True, "ef1": True,
              "envy_free": True}
        worst = None
        for i in range(n):
            own = sum(vals[i][g] for g in bundles[i])
            for j in range(n):
                if i == j:
                    continue
                for g in bundles[j]:
                    rest = sum(vals[i][h] for h in bundles[j] if h != g)
                    if own < rest:
                        ok["efx"] = False
                        if (i, j) in cycle_pairs(n):
                            ok["cycle_efx"] = False
                    if worst is None or own - rest < worst:
                        worst = own - rest
                if bundles[j]:
                    tot = sum(vals[i][g] for g in bundles[j])
                    if own < tot - max(vals[i][g] for g in bundles[j]):
                        ok["ef1"] = False
                    if own < tot:
                        ok["envy_free"] = False
        for k in ok:
            out[k] += ok[k]
        if worst is not None and (out["best_slack"] is None
                                  or worst > out["best_slack"]):
            out["best_slack"] = worst
    return out


class TestDefinitions(unittest.TestCase):
    def test_bundles_roundtrip(self):
        alloc = (0, 1, 1, 3, 2)
        bundles = bundles_from_alloc(alloc, 4)
        self.assertEqual(alloc_from_bundles(bundles, 5), alloc)

    def test_efx_vs_ef1_gap(self):
        # Agent 0 values own bundle 5, agent 1's bundle {6, 6}:
        # removing the most-valued good leaves 6 > 5 (not EF1 either);
        # use {9, 1}: EF1 holds (remove 9), EFX fails (remove 1 -> 9).
        vals = ((5, 9, 1, 0), (0, 5, 5, 0), (0, 0, 0, 0), (0, 0, 0, 0))
        alloc = (0, 1, 1, 2)
        self.assertFalse(is_efx(vals, alloc))
        self.assertTrue(is_ef1(vals, alloc))
        self.assertFalse(is_envy_free(vals, alloc))
        self.assertEqual(violations(vals, alloc)[0][:2], (0, 1))
        self.assertEqual(total_deficit(vals, alloc), 4)

    def test_pair_slack_modes(self):
        vals = ((5, 9, 1), (0, 5, 5), (0, 0, 0), (0, 0, 0))
        bundles = bundles_from_alloc((0, 1, 1), 4)
        self.assertEqual(pair_slack(vals, bundles, 0, 1, "efx"), -4)
        self.assertEqual(pair_slack(vals, bundles, 0, 1, "ef1"), 4)
        self.assertEqual(pair_slack(vals, bundles, 0, 1, "ef"), -5)
        self.assertIsNone(pair_slack(vals, bundles, 0, 2, "efx"))

    def test_cycle_pairs(self):
        pairs = cycle_pairs(4)
        self.assertEqual(len(pairs), 8)
        self.assertIn((0, 1), pairs)
        self.assertIn((0, 3), pairs)
        self.assertNotIn((0, 2), pairs)
        self.assertNotIn((1, 3), pairs)

    def test_cycle_efx_not_full(self):
        # Diagonal envy only: 0 envies 2 strongly, neighbours fine.
        vals = ((5, 0, 9, 1, 0), (0, 5, 0, 0, 0), (0, 0, 5, 5, 0),
                (0, 0, 0, 0, 5))
        alloc = (0, 1, 2, 2, 3)
        self.assertTrue(is_cycle_efx(vals, alloc))
        self.assertFalse(is_efx(vals, alloc))

    def test_all_seatings_iff_full(self):
        # EFX for all three distinct seatings of 4 agents <=> full EFX,
        # because every pair is adjacent in some seating.
        seatings = []
        for perm in [(0, 1, 2, 3), (0, 1, 3, 2), (0, 2, 1, 3)]:
            pairs = set()
            for k in range(4):
                a, b = perm[k], perm[(k + 1) % 4]
                pairs.add((a, b))
                pairs.add((b, a))
            seatings.append(frozenset(pairs))
        rng = random.Random(3)
        for _ in range(6):
            vals = random_instance(rng, 4, 6, 0, 9)
            for alloc in itertools.product(range(4), repeat=6):
                self.assertEqual(
                    all(is_efx(vals, alloc, p) for p in seatings),
                    is_efx(vals, alloc))

    def test_single_good(self):
        vals = ((5,), (9,), (1,), (0,))
        for alloc in itertools.product(range(4), repeat=1):
            self.assertTrue(is_efx(vals, alloc))

    def test_zero_good_not_innocuous(self):
        # A universally zero-valued good in j's bundle forces
        # v_i(A_i) >= v_i(A_j) (removing the zero good changes
        # nothing), so adding it can destroy EFX.
        vals = ((5, 6), (0, 5), (0, 0), (0, 0))
        self.assertTrue(is_efx(vals, (0, 1)))
        vals2 = tuple(row + (0,) for row in vals)
        self.assertFalse(is_efx(vals2, (0, 1, 1)))  # zero good to agent 1
        self.assertTrue(is_efx(vals2, (0, 1, 0)))   # zero good to agent 0

    def test_chores_all_to_one_is_efx(self):
        # Under the goods definition, giving every chore to one agent
        # is always EFX: others face a bundle whose least-valued
        # (most negative) item removal leaves a nonpositive rest.
        rng = random.Random(5)
        for _ in range(20):
            vals = tuple(tuple(rng.randint(-9, -1) for _ in range(6))
                         for _ in range(4))
            for owner in range(4):
                self.assertTrue(is_efx(vals, (owner,) * 6))

    def test_scaling_invariance(self):
        rng = random.Random(7)
        vals = random_instance(rng, 4, 7, 0, 9)
        scaled = tuple(tuple(3 * v for v in row) for row in vals)
        self.assertEqual(census(vals)["efx"], census(scaled)["efx"])
        self.assertEqual(census(scaled)["best_slack"],
                         3 * census(vals)["best_slack"])

    def test_agent_and_good_permutation_invariance(self):
        rng = random.Random(9)
        vals = random_instance(rng, 4, 7, 0, 9)
        base = census(vals)["efx"]
        perm_agents = (2, 0, 3, 1)
        vals_a = tuple(vals[i] for i in perm_agents)
        self.assertEqual(census(vals_a)["efx"], base)
        perm_goods = (3, 0, 6, 1, 5, 2, 4)
        vals_g = tuple(tuple(row[g] for g in perm_goods) for row in vals)
        self.assertEqual(census(vals_g)["efx"], base)

    def test_fraction_valuations(self):
        vals = tuple(tuple(Fraction(v, 3) for v in row) for row in
                     ((5, 9, 1), (0, 5, 5), (0, 0, 0), (0, 0, 0)))
        self.assertEqual(min_slack(vals, (0, 1, 1)), Fraction(-4, 3))
        self.assertIsInstance(nash_welfare(vals, (0, 1, 1)), Fraction)


class TestCensusAndSearch(unittest.TestCase):
    def test_census_matches_brute_oracle(self):
        rng = random.Random(13)
        gens = [lambda r: random_instance(r, 4, 6, 0, 9),
                lambda r: binary_instance(r, 4, 6),
                lambda r: identical_instance(r, 4, 6, 0, 9),
                lambda r: sparse_instance(r, 4, 6),
                lambda r: correlated_instance(r, 4, 6),
                lambda r: random_instance(r, 4, 6, -5, 9)]
        for gen in gens:
            for _ in range(3):
                vals = gen(rng)
                c = census(vals)
                b = brute_counts(vals)
                for k in ("efx", "cycle_efx", "ef1", "envy_free",
                          "best_slack"):
                    self.assertEqual(c[k], b[k], (k, vals))
                self.assertEqual(c["total"], 4 ** 6)
                self.assertEqual(min_slack(vals, c["best_alloc"]),
                                 c["best_slack"])

    def test_census_ordering(self):
        rng = random.Random(17)
        for _ in range(10):
            vals = random_instance(rng, 4, 7, 0, 9)
            c = census(vals)
            self.assertLessEqual(c["envy_free"], c["efx"])
            self.assertLessEqual(c["efx"], c["cycle_efx"])
            self.assertLessEqual(c["efx"], c["ef1"])
            self.assertEqual(c["cycle_not_full"],
                             c["cycle_efx"] - c["efx"])
            self.assertGreater(c["efx"], 0)  # m=7 <= 10 regime
            self.assertGreaterEqual(c["best_slack"], 0)
            self.assertGreaterEqual(c["best_cycle_slack"],
                                    c["best_slack"])

    def test_find_efx_matches_census(self):
        rng = random.Random(19)
        for _ in range(15):
            vals = random_instance(rng, 4, 8, 0, 9)
            alloc, nodes = find_efx(vals)
            self.assertIsNotNone(alloc)
            self.assertTrue(is_efx(vals, alloc))
            self.assertLess(nodes, 4 ** 8)
        for _ in range(5):
            vals = random_instance(rng, 4, 8, 0, 9)
            alloc, _ = find_efx(vals, cycle_pairs(4))
            self.assertTrue(is_cycle_efx(vals, alloc))

    def test_find_efx_m10_and_m11(self):
        # Spot-check the <=10 goods regime and one step beyond.
        rng = random.Random(23)
        for m in (10, 11, 12):
            for _ in range(10):
                vals = random_instance(rng, 4, m, 0, 9)
                alloc, _ = find_efx(vals)
                self.assertIsNotNone(alloc, (m, vals))
                self.assertTrue(is_efx(vals, alloc))

    def test_find_efx_node_limit(self):
        rng = random.Random(29)
        vals = identical_instance(rng, 4, 12, 0, 99)
        alloc, nodes = find_efx(vals, node_limit=5)
        self.assertIsNone(alloc)
        self.assertGreater(nodes, 5)

    def test_draft_and_greedy(self):
        vals = ((9, 1, 1, 1), (1, 9, 1, 1), (1, 1, 9, 1), (1, 1, 1, 9))
        alloc = draft(vals, [0, 1, 2, 3])
        self.assertEqual(alloc, (0, 1, 2, 3))
        self.assertTrue(is_envy_free(vals, alloc))
        self.assertEqual(greedy_welfare(vals), (0, 1, 2, 3))
        self.assertEqual(len(round_robin_orders(4)), 48)

    def test_local_search_repairs(self):
        rng = random.Random(31)
        for _ in range(15):
            vals = random_instance(rng, 4, 9, 0, 9)
            start = tuple(rng.randrange(4) for _ in range(9))
            alloc, steps = local_search(vals, start)
            self.assertLessEqual(total_deficit(vals, alloc),
                                 total_deficit(vals, start))
            self.assertTrue(is_efx(vals, alloc), (vals, start, alloc))

    def test_extremal_allocations(self):
        rng = random.Random(37)
        for _ in range(8):
            vals = random_instance(rng, 4, 7, 1, 9)
            ext = extremal_allocations(vals)
            for a in ext["welfare_allocs"]:
                self.assertEqual(welfare(vals, a), ext["max_welfare"])
            for a in ext["nash_allocs"]:
                self.assertEqual(nash_welfare(vals, a), ext["max_nash"])
                # max Nash welfare is always EF1 (classical)
                self.assertTrue(is_ef1(vals, a))
            c = census(vals)
            self.assertEqual(c["max_welfare"], ext["max_welfare"])
            self.assertLessEqual(c["max_welfare_efx"], ext["max_welfare"])

    def test_own_values(self):
        vals = ((5, 9, 1), (0, 5, 5), (0, 0, 0), (0, 0, 0))
        self.assertEqual(own_values(vals, (0, 1, 1)), (5, 10, 0, 0))
        self.assertEqual(welfare(vals, (0, 1, 1)), 15)
        self.assertEqual(slacks(vals, (0, 1, 1))[(0, 1)], -4)

    def test_hill_climb_hard(self):
        rng = random.Random(41)
        vals, c, accepted = hill_climb_hard(rng, 4, 6, iters=40)
        self.assertGreater(c["efx"], 0)
        self.assertGreaterEqual(c["best_slack"], 0)
        self.assertEqual(census(vals)["efx"], c["efx"])

    def test_identical_exhaustive_small(self):
        # All identical valuation profiles with values in {0,1,2},
        # m=6: EFX always exists (exact B&B decision each).
        for profile in itertools.product(range(3), repeat=6):
            vals = tuple(profile for _ in range(4))
            alloc, _ = find_efx(vals)
            self.assertIsNotNone(alloc, profile)
            self.assertTrue(is_efx(vals, alloc))

    def test_binary_type_multisets_small(self):
        # All multisets of 5 binary good-types (type = subset of
        # agents valuing the good): EFX always exists.
        types = list(range(16))
        for combo in itertools.combinations_with_replacement(types, 5):
            vals = tuple(tuple(1 if (t >> i) & 1 else 0 for t in combo)
                         for i in range(4))
            alloc, _ = find_efx(vals)
            self.assertIsNotNone(alloc, combo)
            self.assertTrue(is_efx(vals, alloc))


if __name__ == "__main__":
    unittest.main()
