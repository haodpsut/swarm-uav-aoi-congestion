"""E2 (R4-3a): DES TOAN HE THONG, AoI do TRUC TIEP tu dau thoi gian giao cua tung cam bien.

So voi Eq (11) cua solver (t_loop + 2d/V + Wq + tau, khong chia n) va voi bieu thuc trung binh
t_loop + E[C]/n. Ba phuong phap: proposed / coverage / single_station. Gia dinh: xem des_aoi_core.py.

Cach dung:  OMP_NUM_THREADS=1 /usr/bin/python3 e2_des_aoi.py <repo/src> <out_prefix>
Ra: <out_prefix>_runs.csv (moi cau hinh x seed x phuong phap x phuc vu), <out_prefix>_uav.csv,
    <out_prefix>_station.csv, va bang tom tat in ra man hinh.
"""
import csv, math, os, statistics as st, sys, time
from multiprocessing import Pool

SRC = sys.argv[1]
sys.path.insert(0, SRC)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenario import DEFAULTS                                       # noqa: E402
from energy import propulsion_power                                 # noqa: E402
from field import partition_field                                   # noqa: E402
from queue_model import finite_source_wq                            # noqa: E402
import solver                                                       # noqa: E402
from des_aoi_core import simulate_system, analytic, n_loops_of     # noqa: E402

S_MAX, C_TOT = 2, 4
CONFIGS = [(5, 6, True), (5, 9, True), (5, 12, True), (6, 6, True), (6, 9, True), (6, 12, True),
           (15, 12, False)]
SEEDS = range(20)
METHODS = ["proposed", "coverage", "single_station"]
SERVICES = ["det", "exp"]


def setup(L_km, M, sd, use_reach):
    sc = dict(DEFAULTS); sc["L"] = L_km * 1000.0
    V = sc["V"]; tau = sc["E_max"] / sc["charge_power"]; mu = 1.0 / tau
    reach = sc["E_reserve"] * sc["E_max"] / propulsion_power(V) if use_reach else None
    states = solver.uav_states(sc, M, sd)
    _, groups = partition_field(sc["K"], sc["L"], M, sd, clustered=sc.get("clustered", False))
    assert len(groups) == len(states)
    n_sens = [len(g) for g in groups]
    cands = solver.candidate_sites(sc["L"], 3)
    des = {}
    r = solver.strategy_traffic(states, cands, S_MAX, C_TOT, mu, tau, V, reach)
    des["proposed"] = (r["sites"], r["ports"], r["assign"], r["aoi"])
    r = solver.strategy_coverage(states, cands, S_MAX, C_TOT, mu, tau, V, reach)
    des["coverage"] = (r["sites"], r["ports"], r["assign"], r["aoi"])
    cen = [(sc["L"] / 2, sc["L"] / 2)]; asg = [0] * len(states)
    des["single_station"] = (cen, [C_TOT], asg,
                             solver.peak_aoi(states, cen, [C_TOT], asg, mu, tau, V, reach))
    return sc, V, tau, mu, states, n_sens, des


def job(arg):
    L_km, M, sd, use_reach = arg
    sc, V, tau, mu, states, n_sens, des = setup(L_km, M, sd, use_reach)
    runs, uavs, stas = [], [], []
    for meth in METHODS:
        sites, ports, assign, aoi = des[meth]
        base = dict(L_km=L_km, M=M, reach=int(use_reach), seed=sd, method=meth)
        if not math.isfinite(aoi):
            runs.append(dict(base, service="", feasible=0))
            continue
        an = analytic(states, sites, ports, assign, V, tau, finite_source_wq)
        eq11 = max(a["eq11"] for a in an)
        avg = max(a["avg"] for a in an)
        for svc in SERVICES:
            r = simulate_system(states, n_sens, sites, ports, assign, V, tau, service=svc, seed=sd)
            # Eq (11) va bieu thuc trung binh nhung thay Wq mo hinh bang cho DES theo tram
            wst = {x["station"]: x["wait_des"] for x in r["station"]}
            eq11_dw = max(states[a["uav"]]["t_loop"] + (a["eq11"] - states[a["uav"]]["t_loop"])
                          - a["wq_model"] + (wst[a["station"]] if math.isfinite(wst[a["station"]]) else 0.0)
                          for a in an)
            runs.append(dict(base, service=svc, feasible=1, aoi_solver=aoi, eq11=eq11, avg_model=avg,
                             eq11_deswait=eq11_dw, des_mean=r["A_mean"], des_max=r["A_max"],
                             des_chg=r["A_chg"], nloop_med=st.median(n_loops_of(states))))
            ana = {a["uav"]: a for a in an}
            for u in r["uav"]:
                uavs.append(dict(base, service=svc, **u, eq11_uav=ana[u["uav"]]["eq11"],
                                 avg_uav=ana[u["uav"]]["avg"], wq_model=ana[u["uav"]]["wq_model"]))
            for x in r["station"]:
                wm = next(a["wq_model"] for a in an if a["station"] == x["station"])
                stas.append(dict(base, service=svc, **x, wq_model_mm=wm))
    return runs, uavs, stas


def write(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)


def self_checks():
    from des_aoi_core import simulate_system as sim
    loi = []

    def kiem(dk, ten, ct):
        print("  %s %s  [%s]" % ("DAT " if dk else "HONG", ten, ct)); dk or loi.append(ten)
    for (L_km, M, ur) in [(5, 12, True), (15, 12, False)]:
        for sd in (0, 1):
            sc, V, tau, mu, states, n_sens, des = setup(L_km, M, sd, ur)
            sites, ports, assign, _ = des["proposed"]
            big = [max(1, sum(1 for a in assign if a == s)) for s in range(len(sites))]
            # (1) n_loop = 1, cong >= UAV, phuc vu tat dinh: phai tai lap Eq (11) cua solver
            st1 = [dict(s, tau_fly=s["t_loop"]) for s in states]
            r = sim(st1, n_sens, sites, big, assign, V, tau, n_loop=[1] * len(states))
            an = {a["uav"]: a for a in analytic(st1, sites, big, assign, V, tau, finite_source_wq,
                                               n_loop=[1] * len(states))}
            e1 = max(max(abs(u["mean_peak"] - an[u["uav"]]["eq11"]),
                         abs(u["mean_peak_min"] - an[u["uav"]]["eq11"])) for u in r["uav"])
            sol = solver.peak_aoi(st1, sites, big, assign, mu, tau, V, None)
            kiem(e1 < 1e-6 and abs(r["A_mean"] - sol) < 1e-6,
                 "doi chung DUONG n=1, khong xep hang: DES = Eq(11) tung UAV va = solver.peak_aoi",
                 "L=%d seed %d lech UAV %.1e s, mang %.1e s" % (L_km, sd, e1, abs(r["A_mean"] - sol)))
            # (2) n > 1, khong xep hang: trung binh dinh = t_loop + C/n
            r = sim(states, n_sens, sites, big, assign, V, tau)
            e2 = max(abs(u["mean_peak"] - (u["t_loop"] + (2 * u["d"] / V + tau) / u["n_loop"]))
                     / u["mean_peak"] for u in r["uav"])
            kiem(e2 < 1e-3 and max(u["n_loop"] for u in r["uav"]) > 1,
                 "n>1 khong xep hang: dinh trung binh = t_loop + C/n",
                 "L=%d seed %d sai so tuong doi lon nhat %.1e (cua so huu han)" % (L_km, sd, e2))
            # (3) tat dinh voi hat co dinh (phuc vu mu)
            ra = sim(states, n_sens, sites, ports, assign, V, tau, service="exp", seed=7)
            rb = sim(states, n_sens, sites, ports, assign, V, tau, service="exp", seed=7)
            kiem(ra["A_mean"] == rb["A_mean"] and ra["A_max"] == rb["A_max"]
                 and [x["wait_des"] for x in ra["station"]] == [x["wait_des"] for x in rb["station"]],
                 "chay hai lan cung hat cho ket qua giong het", "L=%d seed %d" % (L_km, sd))
    return loi


def main():
    pre = sys.argv[2]
    print("== TU KIEM ==", flush=True)
    loi = self_checks()
    if loi:
        print("⛔ TU KIEM HONG, DUNG:", loi); return 1
    t0 = time.time()
    args = [(L, M, sd, ur) for (L, M, ur) in CONFIGS for sd in SEEDS]
    with Pool(int(os.environ.get("NPROC", "8"))) as p:
        res = p.map(job, args, chunksize=1)
    runs = [x for r in res for x in r[0]]
    uavs = [x for r in res for x in r[1]]
    stas = [x for r in res for x in r[2]]
    write(pre + "_runs.csv", runs); write(pre + "_uav.csv", uavs); write(pre + "_station.csv", stas)
    print("chay %.0f s" % (time.time() - t0))

    print("\n== BANG E2: trung binh qua seed kha thi (phut); chenh = (X - DES_mean)/DES_mean ==")
    hdr = ("L M  reach meth     svc  kt  nloop  eq11  avg   DESmean DESmax DESchg eq11DW"
           "  eq11/DES  avg/DES  eq11/DESchg")
    print(hdr)
    for (L, M, ur) in CONFIGS:
        for meth in METHODS:
            for svc in SERVICES:
                sub = [r for r in runs if r["L_km"] == L and r["M"] == M and r["method"] == meth
                       and r["feasible"] and r["service"] == svc]
                nfe = sum(1 for r in runs if r["L_km"] == L and r["M"] == M and r["method"] == meth
                          and r["feasible"])
                if not sub:
                    print("%2d %2d %d %-14s %s  0/20" % (L, M, ur, meth, svc)); continue
                f = lambda k: st.mean(r[k] for r in sub) / 60
                g = lambda k: 100 * st.mean((r[k] - r["des_mean"]) / r["des_mean"] for r in sub)
                print("%2d %2d %d %-14s %s %2d/20 %4.1f %6.2f %5.2f %6.2f %6.2f %6.2f %6.2f %+8.1f%% %+7.1f%% %+8.1f%%"
                      % (L, M, ur, meth, svc, len(sub), st.mean(r["nloop_med"] for r in sub),
                         f("eq11"), f("avg_model"), f("des_mean"), f("des_max"), f("des_chg"),
                         f("eq11_deswait"), g("eq11"), g("avg_model"),
                         100 * st.mean((r["eq11"] - r["des_chg"]) / r["des_chg"] for r in sub)))
    print("\n== THU HANG (seed ca ba phuong phap kha thi) ==")
    for (L, M, ur) in CONFIGS:
        for svc in SERVICES:
            byseed = {}
            for r in runs:
                if r["L_km"] == L and r["M"] == M and r["feasible"] and r["service"] == svc:
                    byseed.setdefault(r["seed"], {})[r["method"]] = r
            full = [s for s, v in byseed.items() if len(v) == 3]
            if not full:
                print("%2d %2d %s: khong seed nao ca ba kha thi" % (L, M, svc)); continue
            out = []
            for key in ("eq11", "des_mean", "avg_model"):
                mm = {m: st.mean(byseed[s][m][key] for s in full) for m in METHODS}
                order = sorted(METHODS, key=mm.get)
                wins = sum(1 for s in full if min(METHODS, key=lambda m: byseed[s][m][key]) == "proposed"
                           and all(byseed[s]["proposed"][key] <= byseed[s][m][key] + 1e-9 for m in METHODS))
                out.append("%s: %s (de xuat tot nhat %d/%d)" % (key, " < ".join(x[:5] for x in order), wins, len(full)))
                # loi ich theo cap so voi tung baseline
                for b in ("coverage", "single_station"):
                    gg = [100 * (byseed[s][b][key] - byseed[s]["proposed"][key]) / byseed[s][b][key] for s in full]
                    out[-1] += " gain/%s %.1f%% [min %.1f%%]" % (b[:6], st.mean(gg), min(gg))
            print("%2d %2d %s n=%d\n    %s" % (L, M, svc, len(full), "\n    ".join(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
