"""Sinh bang kha thi MOI phuong phap + macro loi ich so cap trong vung kha thi (R4-2, R1-8) tu e1b_kha_thi.csv.
Cach dung: python3 emit_feas_all.py e1b_kha_thi.csv <thu_muc_tables>
"""
import csv, sys, os
R = list(csv.DictReader(open(sys.argv[1]))); OUT = sys.argv[2]
ME = ["proposed", "no_cetsp", "coverage", "single_station", "roundrobin"]
g = {(int(r["L_km"]), r["method"]): r for r in R}
Ls = sorted({int(r["L_km"]) for r in R})
zero_from = min(L for L in Ls if all(int(g[(L2, m)]["feasible"]) == 0 for L2 in Ls if L2 >= L for m in ME))
with open(os.path.join(OUT, "tab_feas_all.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_feas_all.py, KHONG sua tay\n")
    f.write("\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule\n$L$ (km) & Prop. & No CETSP & Coverage & Single & RR\\\\\n\\midrule\n")
    for L in Ls:
        if L >= zero_from: break
        f.write("%d & " % L + " & ".join(g[(L, m)]["feasible"] for m in ME) + "\\\\\n")
    f.write("$\\ge %d$ & 0 & 0 & 0 & 0 & 0\\\\\n\\bottomrule\n\\end{tabular}\n" % zero_from)
mac = {"FeasZeroKm": zero_from}
for L in (5, 6):
    for m, k in (("single_station", "Single"), ("coverage", "Cov")):
        r = g[(L, m)]
        mac["Feas%s%sGain" % (k, "Five" if L == 5 else "Six")] = "%.1f" % float(r["paired_gain_mean"])
        mac["Feas%s%sN" % (k, "Five" if L == 5 else "Six")] = r["paired_n"]
with open(os.path.join(OUT, "feas_all_macros.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_feas_all.py, KHONG sua tay\n")
    for k, v in mac.items(): f.write("\\newcommand{\\r%s}{%s}\n" % (k, v))
print(mac)
