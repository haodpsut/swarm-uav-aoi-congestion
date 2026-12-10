"""Sinh bang + macro khan hiem cong (R1-4) tu e5_port_scarce.csv (ma da va) va e5b_doi_chung.csv.
Cach dung: python3 emit_scarce.py e5_port_scarce.csv e5b_doi_chung.csv <thu_muc_tables>
"""
import csv, sys, os
R = list(csv.DictReader(open(sys.argv[1]))); D = list(csv.DictReader(open(sys.argv[2]))); OUT = sys.argv[3]
g = {(int(r["C_tot"]), int(r["M"]), r["method"]): r for r in R}
MS = [6, 12, 18, 24]
with open(os.path.join(OUT, "tab_scarce.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_scarce.py, KHONG sua tay\n")
    f.write("\\begin{tabular}{@{}rrrrrrr@{}}\n\\toprule\n")
    f.write("$C_{\\mathrm{tot}}$ & $M$ & $M/C$ & Prop. & vs.\\ single & vs.\\ cov. & cov.\\\\\n & & & (min) & (\\%) & (\\%) & feas.\\\\\n\\midrule\n")
    for C in (4, 2):
        for M in MS:
            p, s, c = g[(C, M, "proposed")], g[(C, M, "single_station")], g[(C, M, "coverage")]
            f.write("%d & %d & %.1f & %.1f & %.1f & %.1f & %s/20\\\\\n" % (C, M, M / C, float(p["mean_aoi_min"]),
                    float(s["paired_gain_pct_mean"]), float(c["paired_gain_pct_mean"]), c["feasible"]))
        if C == 4: f.write("\\midrule\n")
    f.write("\\bottomrule\n\\end{tabular}\n")
mi = lambda C, M, m: float(g[(C, M, m)]["mean_aoi_min"])
cov = [float(g[(C, M, "coverage")]["paired_gain_pct_mean"]) for C in (2, 4) for M in MS]
mac = dict(ScK=60, ScKm=5, ScMLo=MS[0], ScMHi=MS[-1],
           ScFourLo="%.1f" % mi(4, 6, "proposed"), ScFourHi="%.1f" % mi(4, 24, "proposed"),
           ScTwoLo="%.1f" % mi(2, 6, "proposed"), ScTwoHi="%.1f" % mi(2, 24, "proposed"),
           ScTwoFactor="%.1f" % (mi(2, 24, "proposed") / mi(2, 6, "proposed")),
           ScCovLo="%.1f" % min(cov), ScCovHi="%.1f" % max(cov),
           ScSingleFourLo="%.1f" % float(g[(4, 6, "single_station")]["paired_gain_pct_mean"]),
           ScSingleFourHi="%.1f" % float(g[(4, 24, "single_station")]["paired_gain_pct_mean"]),
           ScSingleTwoMax="%.1f" % max(float(g[(2, M, "single_station")]["paired_gain_pct_mean"]) for M in MS),
           ScCtlLo="%.1f" % float(D[0]["mean_aoi_min"]), ScCtlHi="%.1f" % float(D[-1]["mean_aoi_min"]))
dec = all(float(D[i + 1]["mean_aoi_min"]) < float(D[i]["mean_aoi_min"]) for i in range(len(D) - 1))
print("doi chung giam don dieu:", dec)
with open(os.path.join(OUT, "scarce_macros.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_scarce.py, KHONG sua tay\n")
    for k, v in mac.items(): f.write("\\newcommand{\\r%s}{%s}\n" % (k, v))
print(mac)
