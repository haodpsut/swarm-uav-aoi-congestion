"""Sinh macro cho R4-4 (luat gop T_up) tu e4_hetero.csv va e4b_tach_nguyen_nhan.csv.
Cach dung: python3 emit_hetero.py e4_hetero.csv e4b_tach_nguyen_nhan.csv <thu_muc_tables>
"""
import csv, sys, os, statistics as st
A = [r for r in csv.DictReader(open(sys.argv[1])) if int(r["N"]) > int(r["c"]) and float(r["het_ee"]) > 1.0]
B = list(csv.DictReader(open(sys.argv[2])))
err = [(float(r["wq_mm"]) - float(r["het_ee"])) / float(r["het_ee"]) * 100 for r in A]
ctl = [(float(r["wq_mm"]) - float(r["hom_ee"])) / float(r["hom_ee"]) * 100 for r in A]
cv = [float(r["T_up_cv"]) for r in A]
hi = [e for e, c in zip(err, cv) if c >= 0.2]
under = sum(1 for r in B if float(r["wq_mm"]) < float(r["het_dd"]))
under_hom = sum(1 for r in B if float(r["wq_mm"]) < float(r["hom_dd"]))
mac = dict(HetN=len(A), HetCvMed="%.2f" % st.median(cv), HetCvMax="%.2f" % max(cv),
           HetErrMean="%.1f" % st.mean(err), HetErrLo="%.1f" % min(err), HetErrHi="%.1f" % max(err),
           HetCtlMean="%.1f" % st.mean(ctl), HetHiCvAbs="%.1f" % st.mean(abs(e) for e in hi),
           HetHiCvN=len(hi), HetDetN=len(B), HetUnder=under, HetUnderHom=under_hom,
           HetUnderPct="%.0f" % (100 * under / len(B)))
with open(os.path.join(sys.argv[3], "hetero_macros.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_hetero.py, KHONG sua tay\n")
    for k, v in mac.items(): f.write("\\newcommand{\\r%s}{%s}\n" % (k, v))
print(mac)
