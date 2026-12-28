"""Count UAVs whose patrol loop needs more energy than one charge (Supplementary S-VII).

Eq. (4) gives n_loop = floor(E_use / e_loop). When E_use < e_loop the solver keeps
n_loop = 1 (src/solver.py, src/scenario.py), so the UAV is scored as if it finished the
loop before recharging and its peak AoI is understated. This script does not change
the solver; it recomputes, on the same CETSP tours the solver uses, the ratio

    r = E_use / e_loop,   e_loop = P(V) t_fly + P(0) t_col,

for every UAV and counts
    reserve : r < 1     (the loop draws on the 15% reserve),
    hard    : r < 0.85  (the loop needs more than a full battery, since E_use = 0.85 E_max).

Control: on seed 0 of each configuration the recomputed t_loop must equal
solver.uav_states(..., "cetsp") (the maximum difference is printed and stored).

Usage (from the repository root):
    python3 experiments/r4/count_loop_overrun.py          # all configurations below
    python3 experiments/r4/count_loop_overrun.py --quick  # one configuration, smoke test
Output: results/r4/loop_overrun.csv, one row per configuration.
"""
import csv
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
from scenario import DEFAULTS                                   # noqa: E402
from field import partition_field, _centroid                    # noqa: E402
from comms import collect_time                                  # noqa: E402
from energy import propulsion_power, hover_power                # noqa: E402
from trajectory import optimize_trajectories                    # noqa: E402
from solver import uav_states                                   # noqa: E402

M_GRID = [4, 6, 8, 10, 12, 14, 16, 20]          # grid of per_method_mstar.py

# (study, L in km, M values, seeds, sensors K: None = default K, "8M" = scale study)
CONFIGS = (
    [("feasible-and-mid", L, M_GRID, 20, None) for L in (5, 6, 7, 9)]
    + [("M12-field-sweep", L, [12], 20, None) for L in (8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20)]
    + [("15km-swarm-grid", 15, [1] + M_GRID, 20, None)]
    + [("large-swarm-20km", 20, [20, 30, 40, 50, 60], 10, "8M")]
    + [("single-UAV", L, [1], 20, None) for L in (5, 6, 7)]
)


def count(L_km, M, n_seeds, K_rule):
    sc = dict(DEFAULTS)
    sc["L"] = 1000.0 * L_km
    if K_rule == "8M":
        sc["K"] = 8 * M
    E_use = sc["E_max"] * (1.0 - sc["E_reserve"])
    P_fly, P_hov = propulsion_power(sc["V"]), hover_power()
    n = reserve = hard = 0
    r_min, worst, tloops, ctrl = math.inf, None, [], math.nan
    for sd in range(n_seeds):
        _, groups = partition_field(sc["K"], sc["L"], M, sd,
                                    clustered=sc.get("clustered", False))
        t_fly, _ = optimize_trajectories(groups, 200.0, sc["V"], seed=sd)
        mine = []
        for u, (g, tf) in enumerate(zip(groups, t_fly)):
            cen = _centroid(g)
            mean_d = sum(math.dist(p, cen) for p in g) / len(g)
            tc = len(g) * collect_time(mean_d, sc["packet_bits"])
            r = E_use / (P_fly * tf + P_hov * tc)
            n += 1
            reserve += r < 1.0
            hard += r < 0.85
            tloops.append((tf + tc) / 60.0)
            mine.append(tf + tc)
            if r < r_min:
                r_min, worst = r, (sd, u, (tf + tc) / 60.0)
        if sd == 0:
            ref = uav_states(sc, M, 0, "cetsp")
            ctrl = max(abs(a - b["t_loop"]) for a, b in zip(mine, ref))
    return dict(L_km=L_km, M=M, K=sc["K"], seeds=n_seeds, n_uav=n,
                n_reserve=reserve, n_hard=hard, r_min=round(r_min, 4),
                worst_seed=worst[0], worst_uav=worst[1],
                worst_tloop_min=round(worst[2], 2),
                tloop_min_min=round(min(tloops), 2), tloop_max_min=round(max(tloops), 2),
                control_max_dt_s=round(ctrl, 4))


def main():
    quick = "--quick" in sys.argv
    configs = [("smoke", 15, [12], 2, None)] if quick else CONFIGS
    out_dir = os.path.join(ROOT, "results", "r4")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "loop_overrun_quick.csv" if quick else "loop_overrun.csv")
    rows, done = [], set()
    for study, L_km, Ms, n_seeds, K_rule in configs:
        for M in Ms:
            key = (L_km, M, K_rule)
            if key in done:          # the same configuration in two studies is counted once
                continue
            done.add(key)
            t0 = time.time()
            row = dict(study=study, **count(L_km, M, n_seeds, K_rule))
            rows.append(row)
            print("%-18s L=%2d km M=%2d: reserve %3d, hard %3d of %4d, r_min %.3f, "
                  "t_loop %.1f-%.1f min, control %.3f s, %.0f s"
                  % (study, L_km, M, row["n_reserve"], row["n_hard"], row["n_uav"],
                     row["r_min"], row["tloop_min_min"], row["tloop_max_min"],
                     row["control_max_dt_s"], time.time() - t0), flush=True)
            with open(out, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
    print("=> wrote", os.path.relpath(out, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
