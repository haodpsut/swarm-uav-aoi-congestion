"""E4 (R4-4): thoi gian van hanh KHONG dong nhat trong mot tram.

Luat gop trong ma (solver.peak_aoi): T_up,s = TB cong tau_fly + TB cong 2d/V cua cac UAV gan vao
tram s; lambda_s = 1/T_up,s; roi finite_source_wq(N_s, c_s, T_up,s, tau). Ta doi chieu luat nay
voi DES hang doi cua tram trong do moi UAV dung T_up,m RIENG = tau_fly,m + 2d(m,s)/V.

Moi tram (cua thiet ke proposed/coverage/single o moi cau hinh E2, seed 0-19):
  het_ee : DES, van hanh Exp(T_up,m) rieng, phuc vu Exp(tau)  -> sai so do GOP thuan tuy
  hom_ee : DES, van hanh Exp(TB T_up), phuc vu Exp            -> muc on cua DES vs mo hinh
  het_dd : DES, van hanh tat dinh T_up,m, phuc vu tat dinh     -> he that (bang E2 det; cung pha
           khoi dong dong bo nhu E2: lan den dau tai T_up,m - d/V, de doi chieu cheo tung so)
  het_de : DES, van hanh tat dinh, phuc vu Exp                 -> bang E2 exp
  mo hinh: M/M/c//N voi TB T_up, va M/D xap xi (x0.5).
Cach dung:  OMP_NUM_THREADS=1 /usr/bin/python3 e4_hetero.py <repo/src> <out.csv> [e2_station.csv]
"""
import csv, math, os, statistics as st, sys
from multiprocessing import Pool

sys.path.insert(0, sys.argv[1])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_des_aoi import setup, METHODS, CONFIGS, SEEDS                # noqa: E402
from des_aoi_core import simulate_station, n_loops_of               # noqa: E402
from queue_model import finite_source_wq                            # noqa: E402

NC_EXP = 20000


def job(arg):
    L, M, sd, ur = arg
    sc, V, tau, mu, states, n_sens, des = setup(L, M, sd, ur)
    nl = n_loops_of(states)
    rows = []
    for meth in METHODS:
        sites, ports, assign, aoi = des[meth]
        if not math.isfinite(aoi):
            continue
        # cung chan thoi gian voi DES toan he thong E2 (chu ky lon nhat CA HE, khong rieng tram)
        H_sys = 1000 * max(nl[m] * states[m]["t_loop"] + 2 * math.dist(states[m]["centroid"], sites[assign[m]]) / V + tau
                           for m in range(len(states)))
        for s in range(len(sites)):
            idx = [m for m in range(len(states)) if assign[m] == s]
            if not idx:
                continue
            T = [nl[m] * states[m]["t_loop"] + 2 * math.dist(states[m]["centroid"], sites[s]) / V for m in idx]
            Tm = st.mean(T)
            cv = st.pstdev(T) / Tm
            # dung DUNG luat cua solver (TB tau_fly + TB 2d/V) = TB T_up vi tau_fly = n*t_loop
            w_mm = finite_source_wq(len(idx), ports[s], Tm, tau)[0]
            c = ports[s]
            rows.append(dict(L_km=L, M=M, reach=int(ur), seed=sd, method=meth, station=s, N=len(idx), c=c,
                             T_up_mean=Tm, T_up_cv=cv, T_up_min=min(T), T_up_max=max(T),
                             wq_mm=w_mm, wq_md=0.5 * w_mm,
                             het_ee=simulate_station(T, c, tau, "exp", "exp", NC_EXP, seed=sd),
                             hom_ee=simulate_station([Tm] * len(T), c, tau, "exp", "exp", NC_EXP, seed=sd),
                             het_dd=simulate_station(T, c, tau, "det", "det", 1000,
                                                     init_delay=[-math.dist(states[m]["centroid"], sites[s]) / V for m in idx],
                                                     horizon=H_sys),
                             het_de=simulate_station(T, c, tau, "det", "exp", NC_EXP, seed=sd)))
    return rows


def main():
    args = [(L, M, sd, ur) for (L, M, ur) in CONFIGS for sd in SEEDS]
    with Pool(int(os.environ.get("NPROC", "8"))) as p:
        rows = [x for r in p.map(job, args, chunksize=1) for x in r]
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # tu kiem cheo: het_dd phai trung cho DES toan he thong E2 (det)
    if len(sys.argv) > 3:
        e2 = {(r["L_km"], r["M"], r["seed"], r["method"], r["station"]): float(r["wait_des"])
              for r in csv.DictReader(open(sys.argv[3])) if r["service"] == "det"}
        lech = [abs(e2[(str(r["L_km"]), str(r["M"]), str(r["seed"]), r["method"], str(r["station"]))] - r["het_dd"])
                for r in rows if r["N"] > r["c"]]
        print("%s DES hang doi tram (det/det) trung DES toan he thong E2: lech lon nhat %.2e s tren %d tram"
              % ("DAT " if max(lech) < 1e-3 else "HONG", max(lech), len(lech)))

    q = [r for r in rows if r["N"] > r["c"]]
    print("\nTram co xep hang (N > c): %d / %d tram. Tram N <= c: cho = 0 o moi mo hinh." % (len(q), len(rows)))
    print("\nCV(T_up) trong tram theo cau hinh (moi tram, moi phuong phap):")
    for (L, M, ur) in CONFIGS:
        s_ = [r["T_up_cv"] for r in q if r["L_km"] == L and r["M"] == M]
        if s_:
            print("  L=%2d M=%2d: %3d tram, CV trung vi %.3f, P90 %.3f, max %.3f; max/min T_up lon nhat %.2f"
                  % (L, M, len(s_), st.median(s_), sorted(s_)[int(0.9 * (len(s_) - 1))], max(s_),
                     max(r["T_up_max"] / r["T_up_min"] for r in q if r["L_km"] == L and r["M"] == M)))

    def rel(a, b):
        return 100 * (a - b) / b
    TH = 1.0
    print("\nSai so tuong doi cua mo hinh (%%), chi tram co cho DES tham chieu > %.0f s:" % TH)
    print("  cau hinh      n | gop: MM vs het_ee TB [min,max] | doi chung: MM vs hom_ee TB [min,max] | het_ee vs hom_ee TB | MM vs he that het_dd TB [min,max] | MD vs het_dd TB [min,max]")
    groups = [("L=%d M=%d" % (L, M), [r for r in q if r["L_km"] == L and r["M"] == M]) for (L, M, ur) in CONFIGS]
    groups.append(("TAT CA", q))
    for name, g in groups:
        a = [rel(r["wq_mm"], r["het_ee"]) for r in g if r["het_ee"] > TH]
        b = [rel(r["wq_mm"], r["hom_ee"]) for r in g if r["hom_ee"] > TH]
        h = [rel(r["het_ee"], r["hom_ee"]) for r in g if r["hom_ee"] > TH]
        d = [rel(r["wq_mm"], r["het_dd"]) for r in g if r["het_dd"] > TH]
        e = [rel(r["wq_md"], r["het_dd"]) for r in g if r["het_dd"] > TH]
        f = lambda v: "%+6.1f [%+6.1f,%+6.1f]" % (st.mean(v), min(v), max(v)) if v else "   -"
        print("  %-11s %3d | %s | %s | %+6.1f | %s | %s   (n det>1s: %d)"
              % (name, len(g), f(a), f(b), st.mean(h) if h else float("nan"), f(d), f(e), len(d)))
    # do nhay sai so gop theo CV
    print("\nSai so gop |MM - het_ee|/het_ee theo nhom CV(T_up):")
    for lo, hi in [(0, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.5), (0.5, 10)]:
        v = [abs(rel(r["wq_mm"], r["het_ee"])) for r in q if lo <= r["T_up_cv"] < hi and r["het_ee"] > TH]
        u = [abs(rel(r["wq_mm"], r["hom_ee"])) for r in q if lo <= r["T_up_cv"] < hi and r["hom_ee"] > TH]
        if v:
            print("  CV [%.2f,%.2f): %3d tram, |sai so| TB %.1f%%, max %.1f%%   (doi chung dong nhat TB %.1f%%)"
                  % (lo, hi, len(v), st.mean(v), max(v), st.mean(u) if u else float("nan")))


if __name__ == "__main__":
    main()
