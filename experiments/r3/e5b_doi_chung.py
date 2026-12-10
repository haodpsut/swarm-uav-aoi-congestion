"""E5b doi chung cho E5: C_tot = M (moi UAV mot cong), cung 5 km, K=60, 12c BAT. Khong the tac nghen => AoI phai giam theo M.
Cach dung: python3 e5b_doi_chung.py <repo/src> <out.csv>
"""
import csv, math, sys, statistics as st
from multiprocessing import Pool
sys.path.insert(0, sys.argv[1])
from scenario import DEFAULTS
from solver import solve
def job(a):
    M, sd = a
    sc = dict(DEFAULTS); sc["L"] = 5000.0; sc["K"] = 60; sc["reachability"] = True
    return M, sd, solve(sc, M, sd, "proposed", S_max=2, C_tot=M)
if __name__ == "__main__":
    with Pool(8) as p:
        r = p.map(job, [(M, s) for M in (6, 12, 18, 24) for s in range(20)])
    rows = []
    for M in (6, 12, 18, 24):
        v = [a for m, s, a in r if m == M and math.isfinite(a)]
        rows.append(dict(M=M, C_tot=M, feasible=len(v), mean_aoi_min=st.mean(v) / 60))
        print(rows[-1])
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
