"""E3 (R4-3b): do nhay theo PHA BAN DAU cua thiet ke CO DINH, trong DES toan he thong (E2).

Thiet ke: 5 km M=12 (rang buoc reach BAT) va 15 km M=12 (reach TAT), C_tot=4, seed thiet ke 0-4,
ba phuong phap. Moi thiet ke: 1 lan khoi dong DONG BO (moi UAV roi diem dau tuyen o t=0, pin day,
con n vong) va N_DRAW lan pha NGAU NHIEN: moi UAV co so vong con lai r ~ U{1..n} (muc pin ngau
nhien theo don vi vong) va do tre ban dau delta ~ U[0, T_up + tau) (lech pha lien tuc). Phuc vu
tat dinh (truong hop pha co the quyet dinh; voi phuc vu mu tinh ngau nhien da xoa pha).

Cach dung:  OMP_NUM_THREADS=1 /usr/bin/python3 e3_phase.py <repo/src> <out.csv>
"""
import csv, math, os, random, statistics as st, sys
from multiprocessing import Pool

sys.path.insert(0, sys.argv[1])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_des_aoi import setup, METHODS                                # noqa: E402
from des_aoi_core import simulate_system, n_loops_of                 # noqa: E402

DESIGNS = [(5, 12, True), (15, 12, False)]
DSEEDS = range(5)
N_DRAW = 20


def job(arg):
    L, M, ur, sd = arg
    sc, V, tau, mu, states, n_sens, des = setup(L, M, sd, ur)
    nl = n_loops_of(states)
    rows = []
    for meth in METHODS:
        sites, ports, assign, aoi = des[meth]
        if not math.isfinite(aoi):
            continue
        tup = [nl[m] * states[m]["t_loop"] + 2 * math.dist(states[m]["centroid"], sites[assign[m]]) / V
               for m in range(len(states))]
        for k in range(N_DRAW + 1):
            if k == 0:
                init = None
            else:
                rng = random.Random(1000 * sd + k)
                init = [(rng.uniform(0, tup[m] + tau), rng.randint(1, nl[m])) for m in range(len(states))]
            r = simulate_system(states, n_sens, sites, ports, assign, V, tau, service="det", init=init)
            rows.append(dict(L_km=L, M=M, seed=sd, method=meth, draw=k, sync=int(k == 0),
                             des_mean=r["A_mean"], des_max=r["A_max"], des_chg=r["A_chg"],
                             wait=";".join("%.3f" % x["wait_des"] for x in r["station"]),
                             wait_max_station=max(x["wait_des"] for x in r["station"]), eq11=aoi))
    return rows


def main():
    args = [(L, M, ur, sd) for (L, M, ur) in DESIGNS for sd in DSEEDS]
    with Pool(int(os.environ.get("NPROC", "8"))) as p:
        rows = [x for r in p.map(job, args, chunksize=1) for x in r]
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("E3: thiet ke co dinh, dong bo vs %d pha ngau nhien (phut; trai rong = (max-min)/TB ngau nhien)" % N_DRAW)
    print("L  M seed meth          | DESmean dongbo  ngau nhien min/TB/max  trai% | DESmax dongbo ngau nhien min/max | cho lon nhat tram (s) dongbo ngau nhien min/max")
    for (L, M, ur) in DESIGNS:
        for sd in DSEEDS:
            for meth in METHODS:
                sub = [r for r in rows if r["L_km"] == L and r["seed"] == sd and r["method"] == meth]
                if not sub:
                    print("%2d %2d %d %-14s kha thi: KHONG" % (L, M, sd, meth)); continue
                s0 = sub[0]; rr = sub[1:]
                a = [r["des_mean"] / 60 for r in rr]; b = [r["des_max"] / 60 for r in rr]
                wq = [r["wait_max_station"] for r in rr]
                print("%2d %2d %d %-14s | %6.2f   %6.2f/%6.2f/%6.2f  %5.2f | %6.2f  %6.2f/%6.2f | %7.1f  %7.1f/%7.1f"
                      % (L, M, sd, meth, s0["des_mean"] / 60, min(a), st.mean(a), max(a),
                         100 * (max(a) - min(a)) / st.mean(a), s0["des_max"] / 60, min(b), max(b),
                         s0["wait_max_station"], min(wq), max(wq)))
    print("\nThu hang theo tung lan rut pha (cung chi so rut cho ca ba phuong phap), DES_mean:")
    for (L, M, ur) in DESIGNS:
        for sd in DSEEDS:
            ok = [m for m in METHODS if any(r["L_km"] == L and r["seed"] == sd and r["method"] == m for r in rows)]
            if len(ok) < 3:
                print("%2d seed %d: chi %s kha thi" % (L, sd, ok)); continue
            wins = 0; orders = set()
            for k in range(N_DRAW + 1):
                v = {r["method"]: r["des_mean"] for r in rows
                     if r["L_km"] == L and r["seed"] == sd and r["draw"] == k}
                o = tuple(sorted(METHODS, key=v.get)); orders.add(o)
                wins += o[0] == "proposed"
            print("%2d seed %d: de xuat tot nhat %d/%d lan, %d thu tu khac nhau: %s"
                  % (L, sd, wins, N_DRAW + 1, len(orders), " | ".join("<".join(x[:5] for x in o) for o in orders)))


if __name__ == "__main__":
    main()
