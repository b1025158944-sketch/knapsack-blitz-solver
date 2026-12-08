"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads the single batch file /input/<id>.in, writes answers to
/output/<id>.out. Standard input is never read and standard output is
never used.

Per case the cheapest exact method is picked:
  * every usable item fits            -> their total value
  * n * W small                        -> DP over capacities
  * n * total value small              -> DP over values (min weight)
  * n <= 30ish and neither DP applies -> meet in the middle
  * otherwise                          -> Pareto-frontier DP (safety net)
"""

import bisect
import os

CAP_LIMIT = 2000000
VAL_LIMIT = 2000000


def cap_dp_grouped(items, W):
    """Bounded knapsack over weight groups. Items sharing a weight w are
    interchangeable except for value, so an optimal pick from a group is
    its k highest values for some k; prefix sums make each group one
    transition. Only worth it when W is small and n is large."""
    groups = {}
    for w, v in items:
        if w in groups:
            groups[w].append(v)
        else:
            groups[w] = [v]
    dp = [0] * (W + 1)
    for w, vals in groups.items():
        vals.sort(reverse=True)
        maxk = len(vals)
        if maxk > W // w:
            maxk = W // w
        prefix = [0]
        s = 0
        for i in range(maxk):
            s += vals[i]
            prefix.append(s)
        new = dp[:]
        for c in range(w, W + 1):
            lim = c // w
            if lim > maxk:
                lim = maxk
            best = dp[c]
            cc = c
            for k in range(1, lim + 1):
                cc -= w
                cand = dp[cc] + prefix[k]
                if cand > best:
                    best = cand
            new[c] = best
        dp = new
    return dp[W]


def cap_dp(items, W):
    """DP over capacities. dp[c] = best value with weight at most c."""
    dp = [0] * (W + 1)
    for wt, val in items:
        dp[wt:] = [a if a >= b else b
                   for a, b in zip(dp[wt:], [x + val for x in dp[:W + 1 - wt]])]
    return dp[W]


def val_dp(items, W, total_value):
    """DP over values. dp[v] = least weight achieving exactly value v."""
    INF = 1 << 62
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    cur = 0  # largest value reachable with the items processed so far
    for wt, val in items:
        hi = cur + val
        dp[val:hi + 1] = [a if a <= b + wt else b + wt
                          for a, b in zip(dp[val:hi + 1], dp[:hi + 1 - val])]
        cur = hi
    for v in range(total_value, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _subsets(part, W):
    subs = [(0, 0)]
    for w, v in part:
        subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
    return subs


def mitm(items, W):
    """Meet in the middle for small n."""
    n = len(items)
    half = n // 2
    left = _subsets(items[:half], W)
    left.sort()
    # Prune to nondominated (weight, value) pairs, both increasing.
    ws = []
    vs = []
    best = -1
    for w, v in left:
        if v > best:
            ws.append(w)
            vs.append(v)
            best = v
    ans = 0
    for w2, v2 in _subsets(items[half:], W):
        i = bisect.bisect_right(ws, W - w2) - 1
        if i >= 0:
            tot = v2 + vs[i]
            if tot > ans:
                ans = tot
    return ans


def pareto(items, W):
    """Sparse Pareto-frontier DP; safety net when no bound applies."""
    import heapq
    frontier = [(0, 0)]
    for wt, val in items:
        cand = [(w + wt, v + val) for w, v in frontier if w + wt <= W]
        merged = heapq.merge(frontier, cand)
        out = []
        best = -1
        for w, v in merged:
            if v > best:
                out.append((w, v))
                best = v
        frontier = out
    return frontier[-1][1] if frontier else 0


def solve_case(items, W, total_weight, total_value):
    n = len(items)
    if n == 0:
        return 0
    if total_weight <= W:
        return total_value
    cap_cost = n * W if n * W <= CAP_LIMIT else None
    val_cost = n * total_value if n * total_value <= VAL_LIMIT else None
    if cap_cost is not None and (val_cost is None or cap_cost <= val_cost):
        if W <= 500 and n >= 4 * W:
            return cap_dp_grouped(items, W)
        return cap_dp(items, W)
    if val_cost is not None:
        return val_dp(items, W, total_value)
    if n <= 34:
        return mitm(items, W)
    return pareto(items, W)


def main():
    names = [f for f in os.listdir("/input") if f.endswith(".in")]
    name = names[0]
    case_id = name[:-3]
    with open(os.path.join("/input", name), "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        n = nums[p]
        W = nums[p + 1]
        p += 2
        items = []
        total_weight = 0
        total_value = 0
        free_value = 0  # weight-0 items (outside the spec's weight >= 1)
        for _ in range(n):
            w = nums[p]
            v = nums[p + 1]
            p += 2
            if w <= W and v > 0:
                if w == 0:
                    free_value += v
                else:
                    items.append((w, v))
                    total_weight += w
                    total_value += v
        out.append(str(solve_case(items, W, total_weight, total_value)
                       + free_value))
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", case_id + ".out"), "w") as fh:
        fh.write("\n".join(out))
        if out:
            fh.write("\n")


if __name__ == "__main__":
    main()
