"""Sinh bang + macro cho muc "AoI do tu dau thoi gian giao" (R4-1, R4-3a) tu e2_des_aoi_runs.csv.
Phuc vu tat dinh (det), chi hat kha thi. Lai ich so cap tren cac hat ca ba phuong phap cung kha thi.
Cach dung: python3 emit_des_aoi.py e2_des_aoi_runs.csv <thu_muc_tables>
"""
import csv, sys, os, statistics as st
R = [r for r in csv.DictReader(open(sys.argv[1])) if r["service"] == "det"]
OUT = sys.argv[2]
CFG = [(5, 6), (5, 9), (5, 12), (6, 6), (6, 9), (6, 12), (15, 12)]
mins = lambda x: float(x) / 60.0
rows, mac = [], {}
for L, M in CFG:
    sub = [r for r in R if int(r["L_km"]) == L and int(r["M"]) == M]
    by = {}
    for r in sub:
        if r["feasible"] == "1":
            by.setdefault(int(r["seed"]), {})[r["method"]] = r
    prop = [v["proposed"] for v in by.values() if "proposed" in v]
    e11 = st.mean(mins(r["eq11"]) for r in prop)
    chg = st.mean(mins(r["des_chg"]) for r in prop)
    allm = st.mean(mins(r["des_mean"]) for r in prop)
    nl = st.median(float(r["nloop_med"]) for r in prop)
    common = [v for v in by.values() if all(k in v for k in ("proposed", "single_station", "coverage"))]
    def gain(base, key):
        return st.mean((float(v[base][key]) - float(v["proposed"][key])) / float(v[base][key]) * 100 for v in common)
    wins = sum(1 for v in common if float(v["proposed"]["des_mean"]) <= min(float(v[b]["des_mean"]) for b in ("single_station", "coverage")) + 1e-9)
    rows.append((L, M, len(prop), nl, e11, chg, allm, (e11 - allm) / allm * 100,
                 gain("single_station", "eq11"), gain("single_station", "des_mean"),
                 gain("coverage", "eq11"), gain("coverage", "des_mean"), wins, len(common)))
for r in rows: print(r)
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "tab_des_aoi.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_des_aoi.py tu e2_des_aoi_runs.csv, KHONG sua tay\n")
    f.write("\\begin{tabular}{@{}rrrrrrrr@{}}\n\\toprule\n")
    f.write("$L$ & $M$ & $n_{\\mathrm{loop}}$ & \\eqref{eq:peak_m} & DES, chg. & DES, all & "
            "\\multicolumn{2}{c}{gain vs.\\ single (\\%)}\\\\\n")
    f.write("(km) & & (med.) & (min) & (min) & (min) & \\eqref{eq:peak_m} & DES, all\\\\\n\\midrule\n")
    for (L, M, n, nl, e11, chg, allm, gap, gs11, gsd, gc11, gcd, w, nc) in rows:
        f.write("%d & %d & %.0f & %.1f & %.1f & %.1f & %.1f & %.1f\\\\\n" % (L, M, nl, e11, chg, allm, gs11, gsd))
    f.write("\\bottomrule\n\\end{tabular}\n")
fe = [r for r in rows if r[0] <= 6]
m15 = [r for r in rows if r[0] == 15][0]
k512 = [r for r in rows if r[0] == 5 and r[1] == 12][0]
mac = dict(DesAoiGapLo="%.0f" % min(r[7] for r in fe), DesAoiGapHi="%.0f" % max(r[7] for r in fe),
           DesAoiGapMain="%.1f" % m15[7],
           DesAoiChgDevMax="%.1f" % max(abs(r[4] - r[5]) / r[5] * 100 for r in rows),
           DesAoiFiveTwelveSingle="%.1f" % k512[9], DesAoiFiveTwelveWins="%d" % k512[12],
           DesAoiFiveTwelveN="%d" % k512[13])
# do lech (11) so voi dinh gan sac do bang DES, THEO PHUONG PHAP, va loi ich do bang DES (dinh gan sac)
def dev(method, L, M):
    v = [r for r in R if int(r["L_km"]) == L and int(r["M"]) == M and r["method"] == method and r["feasible"] == "1"]
    return st.mean((float(r["eq11"]) - float(r["des_chg"])) / float(r["des_chg"]) * 100 for r in v)
def chg_gain(base, L, M):
    by = {}
    for r in R:
        if int(r["L_km"]) == L and int(r["M"]) == M and r["feasible"] == "1":
            by.setdefault(r["seed"], {})[r["method"]] = r
    c = [v for v in by.values() if len(v) == 3]
    return st.mean((float(v[base]["des_chg"]) - float(v["proposed"]["des_chg"])) / float(v[base]["des_chg"]) * 100 for v in c)
FE = [c for c in CFG if c[0] <= 6]
mac["DesAoiCovDevMax"] = "%.1f" % max(dev("coverage", L, M) for L, M in CFG)
mac["DesAoiPropDevMax"] = "%.1f" % max(abs(dev("proposed", L, M)) for L, M in CFG)
gs = [chg_gain("single_station", L, M) for L, M in FE]; gc = [chg_gain("coverage", L, M) for L, M in FE]
mac.update(DesAoiChgSingleLo="%.1f" % min(gs), DesAoiChgSingleHi="%.1f" % max(gs),
           DesAoiChgCovLo="%.1f" % min(gc), DesAoiChgCovHi="%.1f" % max(gc),
           DesAoiAllUpLo="%.0f" % min(100 - 100 / (1 + r[7] / 100) for r in fe),
           DesAoiAllUpHi="%.0f" % max(100 - 100 / (1 + r[7] / 100) for r in fe))
with open(os.path.join(OUT, "des_aoi_macros.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_des_aoi.py, KHONG sua tay\n")
    for k, v in mac.items():
        f.write("\\newcommand{\\r%s}{%s}\n" % (k, v))
print(mac)
