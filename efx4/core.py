"""EFX allocations for four additive agents: exact census, search, heuristics.

Definitions used throughout (stated explicitly because the lab only read
the abstract of arXiv:2612.36871):

* There are ``n`` agents (the lab focuses on ``n = 4``) and ``m``
  indivisible goods.  Agent ``i`` values good ``g`` at ``vals[i][g]``
  and valuations are additive: the value of a bundle is the sum.
* An allocation is complete: every good goes to exactly one agent.
  It is represented either as ``alloc`` (owner of each good) or as
  ``bundles`` (tuple of tuples of goods, one per agent).
* EFX (envy-freeness up to any good): for every pair ``i != j`` and
  every good ``g`` in ``j``'s bundle,
  ``v_i(A_i) >= v_i(A_j - {g})``.  Equivalently, when ``A_j`` is
  nonempty, ``v_i(A_i) >= v_i(A_j) - min_{g in A_j} v_i(g)``.
* Cycle-EFX: the same condition only for neighbouring pairs on the
  cycle ``0-1-2-...-(n-1)-0`` (both directions).
* EF1 replaces ``min`` by ``max`` (some good whose removal kills the
  envy); envy-freeness drops the removal entirely.
* The slack of a pair is ``v_i(A_i) - (v_i(A_j) - min_{g in A_j} v_i(g))``;
  an allocation is EFX iff every pair slack is ``>= 0``.

Goods are assumed to have nonnegative values except where a function
explicitly explores chores (negative values) to show the assumption
matters.  All arithmetic is exact for int/Fraction inputs.
"""

from fractions import Fraction
from itertools import permutations


# ---------------------------------------------------------------- basics

def validate(vals):
    """Check rectangular valuation matrix; return (n, m)."""
    n = len(vals)
    if n == 0:
        raise ValueError("need at least one agent")
    m = len(vals[0])
    for row in vals:
        if len(row) != m:
            raise ValueError("valuation rows must all have the same length")
    return n, m


def bundles_from_alloc(alloc, n):
    bundles = [[] for _ in range(n)]
    for g, owner in enumerate(alloc):
        if not 0 <= owner < n:
            raise ValueError("owner out of range")
        bundles[owner].append(g)
    return tuple(tuple(b) for b in bundles)


def alloc_from_bundles(bundles, m):
    alloc = [None] * m
    for owner, bundle in enumerate(bundles):
        for g in bundle:
            if alloc[g] is not None:
                raise ValueError("good assigned twice")
            alloc[g] = owner
    if any(a is None for a in alloc):
        raise ValueError("allocation is not complete")
    return tuple(alloc)


def bundle_value(vals, i, bundle):
    return sum((vals[i][g] for g in bundle), 0)


def value_matrix(vals, bundles):
    """V[i][j] = value agent i assigns to agent j's bundle."""
    n = len(vals)
    return tuple(
        tuple(bundle_value(vals, i, bundles[j]) for j in range(n))
        for i in range(n)
    )


def cycle_pairs(n):
    """Ordered neighbour pairs (i, j) on the cycle, both directions."""
    pairs = set()
    for i in range(n):
        pairs.add((i, (i + 1) % n))
        pairs.add((i, (i - 1) % n))
    pairs.discard((0, 0))
    return frozenset(p for p in pairs if p[0] != p[1])


def pair_slack(vals, bundles, i, j, mode="efx"):
    """Slack of ordered pair (i, j); >= 0 means i does not envy j.

    ``mode`` is "efx" (remove least-valued good of j for i), "ef1"
    (remove most-valued) or "ef" (remove nothing).  An empty bundle
    of j never causes envy, slack is +inf represented as None.
    """
    if not bundles[j]:
        return None
    own = bundle_value(vals, i, bundles[i])
    total = bundle_value(vals, i, bundles[j])
    if mode == "ef":
        return own - total
    item_values = [vals[i][g] for g in bundles[j]]
    if mode == "efx":
        return own - (total - min(item_values))
    if mode == "ef1":
        return own - (total - max(item_values))
    raise ValueError("unknown mode %r" % (mode,))


def slacks(vals, alloc, pairs=None, mode="efx"):
    """Dict {(i, j): slack} over ordered pairs with nonempty A_j."""
    n, _ = validate(vals)
    bundles = bundles_from_alloc(alloc, n)
    out = {}
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            if pairs is not None and (i, j) not in pairs:
                continue
            s = pair_slack(vals, bundles, i, j, mode)
            if s is not None:
                out[(i, j)] = s
    return out


def min_slack(vals, alloc, pairs=None, mode="efx"):
    """Minimum pair slack; None if no pair constrains (all in one bundle
    is impossible here unless m == 0, since other bundles may be empty
    but the owner's bundle still constrains everyone else)."""
    ss = slacks(vals, alloc, pairs, mode)
    return min(ss.values()) if ss else None


def violations(vals, alloc, pairs=None, mode="efx"):
    """List of (i, j, deficit) with deficit > 0, sorted by deficit desc."""
    out = [(i, j, -s) for (i, j), s in slacks(vals, alloc, pairs, mode).items()
           if s < 0]
    return sorted(out, key=lambda t: -t[2])


def total_deficit(vals, alloc, pairs=None, mode="efx"):
    return sum((d for _, _, d in violations(vals, alloc, pairs, mode)), 0)


def is_efx(vals, alloc, pairs=None):
    return not violations(vals, alloc, pairs, "efx")


def is_cycle_efx(vals, alloc):
    n, _ = validate(vals)
    return is_efx(vals, alloc, cycle_pairs(n))


def is_ef1(vals, alloc):
    return not violations(vals, alloc, None, "ef1")


def is_envy_free(vals, alloc):
    return not violations(vals, alloc, None, "ef")


def welfare(vals, alloc):
    """Utilitarian welfare: sum of own-bundle values."""
    n, _ = validate(vals)
    bundles = bundles_from_alloc(alloc, n)
    return sum((bundle_value(vals, i, bundles[i]) for i in range(n)), 0)


def nash_welfare(vals, alloc):
    """Product of own-bundle values (exact for int/Fraction inputs)."""
    n, _ = validate(vals)
    bundles = bundles_from_alloc(alloc, n)
    out = Fraction(1)
    for i in range(n):
        out *= bundle_value(vals, i, bundles[i])
    return out


def own_values(vals, alloc):
    n, _ = validate(vals)
    bundles = bundles_from_alloc(alloc, n)
    return tuple(bundle_value(vals, i, bundles[i]) for i in range(n))


# ---------------------------------------------------------------- census

def _subset_tables(vals):
    """S[i][mask], MN[i][mask], MX[i][mask] over subsets of goods."""
    n, m = validate(vals)
    size = 1 << m
    S = [[0] * size for _ in range(n)]
    MN = [[0] * size for _ in range(n)]
    MX = [[0] * size for _ in range(n)]
    for i in range(n):
        row = vals[i]
        for mask in range(1, size):
            lsb = mask & -mask
            g = lsb.bit_length() - 1
            prev = mask ^ lsb
            S[i][mask] = S[i][prev] + row[g]
            if prev == 0:
                MN[i][mask] = MX[i][mask] = row[g]
            else:
                MN[i][mask] = min(MN[i][prev], row[g])
                MX[i][mask] = max(MX[i][prev], row[g])
    return S, MN, MX


def census(vals):
    """Exact census over all n**m complete allocations.

    Returns a dict with counts of EFX / cycle-EFX / EF1 / envy-free
    allocations, cycle-EFX-but-not-EFX count, best (maximum) minimum
    slack overall and on the cycle, an allocation attaining the best
    slack, and max welfare overall / among EFX / among cycle-EFX.
    Practical for n=4, m<=10.
    """
    n, m = validate(vals)
    S, MN, MX = _subset_tables(vals)
    cyc = cycle_pairs(n)
    masks = [0] * n
    alloc = [0] * m
    out = {
        "total": 0, "efx": 0, "cycle_efx": 0, "ef1": 0, "envy_free": 0,
        "cycle_not_full": 0,
        "best_slack": None, "best_cycle_slack": None, "best_alloc": None,
        "max_welfare": None, "max_welfare_efx": None,
        "max_welfare_cycle": None,
        "max_diagonal_envy_in_cycle_efx": None,
    }

    def rec(g):
        if g == m:
            out["total"] += 1
            own = [S[i][masks[i]] for i in range(n)]
            s_min = None
            sc_min = None
            ef1 = True
            ef = True
            diag_envy = None
            for i in range(n):
                Si, MNi, MXi = S[i], MN[i], MX[i]
                oi = own[i]
                for j in range(n):
                    if i == j or masks[j] == 0:
                        continue
                    tot = Si[masks[j]]
                    d = oi - (tot - MNi[masks[j]])
                    if s_min is None or d < s_min:
                        s_min = d
                    if (i, j) in cyc:
                        if sc_min is None or d < sc_min:
                            sc_min = d
                    elif diag_envy is None or -d > diag_envy:
                        diag_envy = -d
                    if oi < tot - MXi[masks[j]]:
                        ef1 = False
                    if oi < tot:
                        ef = False
            wel = sum(own)
            if out["max_welfare"] is None or wel > out["max_welfare"]:
                out["max_welfare"] = wel
            is_full = s_min is None or s_min >= 0
            is_cyc = sc_min is None or sc_min >= 0
            if is_full:
                out["efx"] += 1
                if out["max_welfare_efx"] is None or wel > out["max_welfare_efx"]:
                    out["max_welfare_efx"] = wel
            if is_cyc:
                out["cycle_efx"] += 1
                if not is_full:
                    out["cycle_not_full"] += 1
                if (out["max_welfare_cycle"] is None
                        or wel > out["max_welfare_cycle"]):
                    out["max_welfare_cycle"] = wel
                if diag_envy is not None and (
                        out["max_diagonal_envy_in_cycle_efx"] is None
                        or diag_envy > out["max_diagonal_envy_in_cycle_efx"]):
                    out["max_diagonal_envy_in_cycle_efx"] = diag_envy
            if ef1:
                out["ef1"] += 1
            if ef:
                out["envy_free"] += 1
            if s_min is not None and (
                    out["best_slack"] is None or s_min > out["best_slack"]):
                out["best_slack"] = s_min
                out["best_alloc"] = tuple(alloc)
            if sc_min is not None and (
                    out["best_cycle_slack"] is None
                    or sc_min > out["best_cycle_slack"]):
                out["best_cycle_slack"] = sc_min
            return
        bit = 1 << g
        for owner in range(n):
            masks[owner] |= bit
            alloc[g] = owner
            rec(g + 1)
            masks[owner] &= ~bit

    rec(0)
    return out


# ---------------------------------------------------------------- search

def find_efx(vals, pairs=None, node_limit=None):
    """Branch-and-bound search for an EFX allocation (exact).

    Goods are assigned in decreasing order of their maximum value.
    Pruning (valid for nonnegative valuations): the right-hand side
    ``v_i(A_j) - min_{g in A_j} v_i(g)`` never decreases as ``A_j``
    grows, while agent ``i`` can still gain at most the sum of the
    remaining goods' values; if even that cannot reach the current
    right-hand side, the branch is hopeless.

    Returns (alloc or None, nodes).  ``alloc`` is None either because
    no EFX allocation exists (search exhausted) or because
    ``node_limit`` was hit; check ``nodes`` against the limit.
    """
    n, m = validate(vals)
    if pairs is None:
        pairs = frozenset((i, j) for i in range(n) for j in range(n)
                          if i != j)
    nonnegative = all(vals[i][g] >= 0 for i in range(n) for g in range(m))
    order = sorted(range(m), key=lambda g: -max(vals[i][g] for i in range(n)))
    # remaining[i][k] = sum of vals[i][order[k:]] (positive part if chores)
    remaining = [[0] * (m + 1) for _ in range(n)]
    for i in range(n):
        for k in range(m - 1, -1, -1):
            v = vals[i][order[k]]
            remaining[i][k] = remaining[i][k + 1] + (v if v > 0 else 0)
    bundles = [[] for _ in range(n)]
    own = [0] * n
    alloc = [None] * m
    nodes = [0]

    def hopeless(k):
        # k goods assigned so far (order[:k])
        for i in range(n):
            reach = own[i] + remaining[i][k]
            for j in range(n):
                if (i, j) not in pairs or not bundles[j]:
                    continue
                rhs = (sum(vals[i][g] for g in bundles[j])
                       - min(vals[i][g] for g in bundles[j]))
                if reach < rhs:
                    return True
        return False

    def rec(k):
        nodes[0] += 1
        if node_limit is not None and nodes[0] > node_limit:
            return False
        if k == m:
            return is_efx(vals, tuple(alloc), pairs)
        if nonnegative and hopeless(k):
            return False
        g = order[k]
        owners = sorted(range(n), key=lambda o: -vals[o][g])
        for owner in owners:
            bundles[owner].append(g)
            own[owner] += vals[owner][g]
            alloc[g] = owner
            if rec(k + 1):
                return True
            bundles[owner].pop()
            own[owner] -= vals[owner][g]
            alloc[g] = None
            if node_limit is not None and nodes[0] > node_limit:
                return False
        return False

    found = rec(0)
    return (tuple(alloc) if found else None), nodes[0]


def draft(vals, order):
    """Sequential picking: agents in ``order`` (cycled) take their
    favourite remaining good (ties: lowest index)."""
    n, m = validate(vals)
    remaining = set(range(m))
    alloc = [None] * m
    turn = 0
    while remaining:
        i = order[turn % len(order)]
        g = max(remaining, key=lambda g: (vals[i][g], -g))
        alloc[g] = i
        remaining.discard(g)
        turn += 1
    return tuple(alloc)


def round_robin_orders(n):
    """All n! cyclic picking orders starting anywhere, plus snake orders."""
    orders = []
    for perm in permutations(range(n)):
        orders.append(list(perm))
        orders.append(list(perm) + list(reversed(perm)))  # snake
    return orders


def greedy_welfare(vals):
    """Give each good to the agent valuing it most (ties: lowest index)."""
    n, m = validate(vals)
    return tuple(max(range(n), key=lambda i: (vals[i][g], -i))
                 for g in range(m))


def local_search(vals, alloc, pairs=None, max_steps=1000):
    """Steepest descent on (total EFX deficit, -welfare) via single
    moves and swaps.  Returns (alloc, steps)."""
    n, m = validate(vals)
    alloc = list(alloc)

    def score(a):
        return (total_deficit(vals, tuple(a), pairs), -welfare(vals, tuple(a)))

    best = score(alloc)
    steps = 0
    while steps < max_steps and best[0] > 0:
        improved = None
        # single moves
        for g in range(m):
            cur = alloc[g]
            for owner in range(n):
                if owner == cur:
                    continue
                alloc[g] = owner
                s = score(alloc)
                if s < best and (improved is None or s < improved[0]):
                    improved = (s, ("move", g, owner))
            alloc[g] = cur
        # swaps
        for g in range(m):
            for h in range(g + 1, m):
                if alloc[g] == alloc[h]:
                    continue
                alloc[g], alloc[h] = alloc[h], alloc[g]
                s = score(alloc)
                if s < best and (improved is None or s < improved[0]):
                    improved = (s, ("swap", g, h))
                alloc[g], alloc[h] = alloc[h], alloc[g]
        if improved is None:
            break
        best, action = improved
        if action[0] == "move":
            alloc[action[1]] = action[2]
        else:
            _, g, h = action
            alloc[g], alloc[h] = alloc[h], alloc[g]
        steps += 1
    return tuple(alloc), steps


# ---------------------------------------------------------------- instances

def random_instance(rng, n, m, lo=0, hi=9):
    return tuple(tuple(rng.randint(lo, hi) for _ in range(m))
                 for _ in range(n))


def binary_instance(rng, n, m, p_num=1, p_den=2):
    return tuple(tuple(1 if rng.randrange(p_den) < p_num else 0
                       for _ in range(m)) for _ in range(n))


def identical_instance(rng, n, m, lo=0, hi=9):
    row = tuple(rng.randint(lo, hi) for _ in range(m))
    return tuple(row for _ in range(n))


def sparse_instance(rng, n, m, hi=9, zero_num=9, zero_den=10):
    return tuple(
        tuple(0 if rng.randrange(zero_den) < zero_num
              else rng.randint(1, hi) for _ in range(m))
        for _ in range(n))


def correlated_instance(rng, n, m, hi=9):
    base = [rng.randint(0, hi) for _ in range(m)]
    return tuple(
        tuple(max(0, base[g] + rng.randint(-2, 2)) for g in range(m))
        for _ in range(n))


def hill_climb_hard(rng, n, m, iters=200, lo=0, hi=9, start=None):
    """Search for a hard instance: minimise (EFX count, best slack)
    lexicographically by single-entry mutations, exact census each step.

    Returns (vals, census_dict, accepted_mutations)."""
    if start is None:
        vals = [list(row) for row in random_instance(rng, n, m, lo, hi)]
    else:
        vals = [list(row) for row in start]
    cur = census(tuple(tuple(r) for r in vals))
    cur_key = (cur["efx"], cur["best_slack"])
    accepted = 0
    for _ in range(iters):
        i = rng.randrange(n)
        g = rng.randrange(m)
        old = vals[i][g]
        new = rng.randint(lo, hi)
        if new == old:
            continue
        vals[i][g] = new
        cand = census(tuple(tuple(r) for r in vals))
        key = (cand["efx"], cand["best_slack"])
        if key < cur_key:
            cur, cur_key = cand, key
            accepted += 1
        else:
            vals[i][g] = old
    return tuple(tuple(r) for r in vals), cur, accepted


def extremal_allocations(vals):
    """All allocations attaining max utilitarian welfare and all
    attaining max Nash welfare (product of own values), by census.

    Returns dict with ``max_welfare``, ``welfare_allocs``,
    ``max_nash``, ``nash_allocs``.  Practical for n=4, m<=9.
    """
    n, m = validate(vals)
    S, _, _ = _subset_tables(vals)
    masks = [0] * n
    alloc = [0] * m
    out = {"max_welfare": None, "welfare_allocs": [],
           "max_nash": None, "nash_allocs": []}

    def rec(g):
        if g == m:
            own = [S[i][masks[i]] for i in range(n)]
            wel = sum(own)
            nash = Fraction(1)
            for v in own:
                nash *= v
            if out["max_welfare"] is None or wel > out["max_welfare"]:
                out["max_welfare"] = wel
                out["welfare_allocs"] = [tuple(alloc)]
            elif wel == out["max_welfare"]:
                out["welfare_allocs"].append(tuple(alloc))
            if out["max_nash"] is None or nash > out["max_nash"]:
                out["max_nash"] = nash
                out["nash_allocs"] = [tuple(alloc)]
            elif nash == out["max_nash"]:
                out["nash_allocs"].append(tuple(alloc))
            return
        bit = 1 << g
        for owner in range(n):
            masks[owner] |= bit
            alloc[g] = owner
            rec(g + 1)
            masks[owner] &= ~bit

    rec(0)
    return out
