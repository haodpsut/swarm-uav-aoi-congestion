"""E0 (R4-1): n_loop that bang CETSP (Mac, CPU), va hai bieu thuc dinh:
  (11)  t_loop + 2d/V + Wq + tau_charge        (dinh gan lan sac, dang dung)
  (avg) t_loop + (2d/V + Wq + tau_charge)/n    (trung binh cac dinh theo Eq (2), R4)
So thu hang cac phuong phap va gia tri, tren cau hinh trac nghiem co ma.
Cach dung: python3 e0_nloop.py <repo/src> <out.csv>
"""
import csv, math, sys, statistics as st
sys.path.insert(0, sys.argv[1])
from scenario import DEFAULTS
import solver
from solver import uav_states, candidate_sites, strategy_traffic, strategy_coverage
from queue_model import finite_source_wq  # noqa

rows = []
for L in (5, 6, 15):
    for M in (4, 8, 12):
        sc = dict(DEFAULTS); sc["L"] = L * 1000.0
        V = sc["V"]
        for sd in range(20):
            states = uav_states(sc, M, sd)
            E_use = sc["E_max"] * (1 - sc["E_reserve"])
            for i, s in enumerate(states):
                n = round(s["tau_fly"] / s["t_loop"])
                rows.append(dict(L_km=L, M=M, seed=sd, uav=i, t_loop=s["t_loop"], n_loop=n))
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for L in (5, 6, 15):
    for M in (4, 8, 12):
        ns = [r["n_loop"] for r in rows if r["L_km"] == L and r["M"] == M]
        print("L=%2d M=%2d n_loop min %d trung vi %g max %d  ti le n>1 %.0f%%"
              % (L, M, min(ns), st.median(ns), max(ns), 100 * sum(n > 1 for n in ns) / len(ns)), flush=True)
