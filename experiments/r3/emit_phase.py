"""Sinh macro R4-3b (pha ban dau) tu e3_phase.csv: do trai cua AoI dinh gan lan sac (muc tieu) va TB moi lan giao
theo pha, va so thiet ke ma thu tu cac phuong phap doi theo pha.
Cach dung: python3 emit_phase.py e3_phase.csv <thu_muc_tables>
"""
import csv, sys, os, statistics as st
R = list(csv.DictReader(open(sys.argv[1])))
g = {}
for r in R: g.setdefault((r["L_km"], r["seed"], r["method"]), []).append(r)
spread = lambda rs, k: (max(float(r[k]) for r in rs) - min(float(r[k]) for r in rs)) / st.mean(float(r[k]) for r in rs) * 100
sc = [spread(v, "des_chg") for v in g.values()]; sm = [spread(v, "des_mean") for v in g.values()]
designs, changed, ndraw = 0, 0, len(next(iter(g.values())))
for (L, sd) in sorted({(k[0], k[1]) for k in g}):
    ms = [m for m in ("proposed", "single_station", "coverage") if (L, sd, m) in g]
    if len(ms) < 3: continue
    designs += 1
    orders = set()
    for i in range(ndraw):
        orders.add(tuple(sorted(ms, key=lambda m: float(g[(L, sd, m)][i]["des_chg"]))))
    changed += len(orders) > 1
mac = dict(PhDesigns=len(g), PhDraws=ndraw - 1, PhChgSpreadMax="%.1f" % max(sc), PhMeanSpreadMax="%.1f" % max(sm),
           PhTriples=designs, PhOrderChanged=changed)
with open(os.path.join(sys.argv[2], "phase_macros.tex"), "w") as f:
    f.write("% sinh boi reviews/r3/mac/emit_phase.py, KHONG sua tay\n")
    for k, v in mac.items(): f.write("\\newcommand{\\r%s}{%s}\n" % (k, v))
print(mac)
