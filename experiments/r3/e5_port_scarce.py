"""E5 (R1-4): khan hiem cong voi K CO DINH, MOI phuong phap, trong VUNG KHA THI (rang buoc 12c BAT).
Khac port_scarce.py cu: K khong tang theo M; L = 5 km (vung kha thi); co baseline; bao ti le kha thi
va loi ich so cap tren cac hat ma ca hai phuong phap cung kha thi.
Cach dung: python3 e5_port_scarce.py <repo/src> <out.csv>
"""
import csv, math, sys, time, statistics as st
sys.path.insert(0, sys.argv[1])
from scenario import DEFAULTS
from solver import solve

METHODS = ["proposed", "coverage", "single_station", "roundrobin", "no_cetsp"]
M_VALUES = [6, 9, 12, 15, 18, 24]
C_FIXED = [2, 4]
L, K, SEEDS = 5000.0, 60, range(20)
rows = []
for C in C_FIXED:
    for M in M_VALUES:
        t0 = time.time()
        res = {}
        for meth in METHODS:
            res[meth] = []
            for sd in SEEDS:
                sc = dict(DEFAULTS); sc["L"] = L; sc["K"] = K; sc["reachability"] = True
                res[meth].append(solve(sc, M, sd, meth, S_max=2, C_tot=C))
        p = res["proposed"]
        for meth in METHODS:
            v = res[meth]
            fin = [x for x in v if math.isfinite(x)]
            pair = [(b - a) / b * 100 for a, b in zip(p, v) if math.isfinite(a) and math.isfinite(b)]
            rows.append(dict(C_tot=C, M=M, K=K, uav_per_port=M / C, method=meth,
                             feasible=len(fin), n=len(v),
                             mean_aoi_min=(st.mean(fin) / 60) if fin else "",
                             paired_n=len(pair),
                             paired_gain_pct_mean=st.mean(pair) if pair else "",
                             paired_gain_pct_min=min(pair) if pair else ""))
        print("C=%d M=%2d " % (C, M) + "  ".join(
            "%s %d/20 %s" % (m[:6], sum(math.isfinite(x) for x in res[m]),
                             ("%.1f" % (st.mean([x for x in res[m] if math.isfinite(x)]) / 60))
                             if any(math.isfinite(x) for x in res[m]) else "-")
            for m in METHODS) + "  (%.0fs)" % (time.time() - t0), flush=True)
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("XONG", sys.argv[2])
