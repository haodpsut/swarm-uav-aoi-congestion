"""E1b (R4-2, R1-8): kha thi (12c) cho MOI phuong phap x co truong, ma DA VA tram 0 cong, luu theo tung hat,
va loi ich so cap cua de xuat tren cac hat ca hai cung kha thi. Mac CPU.
Cach dung: python3 e1b_kha_thi_so_cap.py <repo/src> <out_prefix>
"""
import csv, math, sys, statistics as st
from multiprocessing import Pool
sys.path.insert(0, sys.argv[1])
from scenario import DEFAULTS
from solver import solve
METHODS = ["proposed", "no_cetsp", "coverage", "single_station", "roundrobin"]
L_KM = [5, 6, 7, 8, 9, 10, 12, 15, 20]
M = 12
def job(a):
    L, meth, sd = a
    sc = dict(DEFAULTS); sc["L"] = L * 1000.0; sc["reachability"] = True
    return (L, meth, sd, solve(sc, M, sd, meth))
if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(job, [(L, m, s) for L in L_KM for m in METHODS for s in range(20)])
    with open(sys.argv[2] + "_hat.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["L_km", "method", "seed", "aoi_s"]); w.writerows(res)
    v = {(L, m, s): a for L, m, s, a in res}
    rows = []
    for L in L_KM:
        for m in METHODS:
            fin = [v[(L, m, s)] for s in range(20) if math.isfinite(v[(L, m, s)])]
            pair = [(v[(L, m, s)] - v[(L, "proposed", s)]) / v[(L, m, s)] * 100 for s in range(20)
                    if math.isfinite(v[(L, m, s)]) and math.isfinite(v[(L, "proposed", s)])]
            rows.append(dict(L_km=L, method=m, feasible=len(fin),
                             paired_n=len(pair) if m != "proposed" else "",
                             paired_gain_mean=("%.2f" % st.mean(pair)) if pair and m != "proposed" else "",
                             paired_gain_min=("%.2f" % min(pair)) if pair and m != "proposed" else ""))
            print(rows[-1], flush=True)
    with open(sys.argv[2] + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
