"""E4b: tach nguyen nhan khi M/M/c//N (TB T_up) THAP hon cho DES that (van hanh + phuc vu tat dinh).

Voi moi tram xep hang (N > c, cho that > 1 s) trong e4_hetero.csv, chay them:
  hom_dd      : moi UAV dung TB T_up (dong nhat), tat dinh, khoi dong dong bo   -> chi do tat dinh
  het_dd_rand : T_up,m rieng, tat dinh, 10 pha ngau nhien (TB)                   -> bo hieu ung pha
va dem so tram ma mo hinh thap hon cho that duoi tung bien the.
Cach dung: OMP_NUM_THREADS=1 /usr/bin/python3 e4b_tach_nguyen_nhan.py <repo/src> <e4_hetero.csv> <out.csv>
"""
import csv, math, os, random, statistics as st, sys
from multiprocessing import Pool

sys.path.insert(0, sys.argv[1])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2_des_aoi import setup                                         # noqa: E402
from des_aoi_core import simulate_station, n_loops_of               # noqa: E402

TAU = 480.0


def job(r):
    L, M, sd, ur = int(r["L_km"]), int(r["M"]), int(r["seed"]), bool(int(r["reach"]))
    sc, V, tau, mu, states, n_sens, des = setup(L, M, sd, ur)
    nl = n_loops_of(states)
    sites, ports, assign, _ = des[r["method"]]
    s = int(r["station"])
    idx = [m for m in range(len(states)) if assign[m] == s]
    T = [nl[m] * states[m]["t_loop"] + 2 * math.dist(states[m]["centroid"], sites[s]) / V for m in idx]
    c = ports[s]
    Tm = st.mean(T)
    hom = simulate_station([Tm] * len(T), c, tau, "det", "det", 1000)
    rr = []
    for k in range(10):
        g = random.Random(100 * sd + k)
        rr.append(simulate_station(T, c, tau, "det", "det", 1000,
                                   init_delay=[g.uniform(0, x + tau) for x in T]))
    return dict(r, hom_dd=hom, het_dd_rand_mean=st.mean(rr), het_dd_rand_min=min(rr), het_dd_rand_max=max(rr))


def main():
    R = [r for r in csv.DictReader(open(sys.argv[2])) if int(r["N"]) > int(r["c"]) and float(r["het_dd"]) > 1]
    with Pool(int(os.environ.get("NPROC", "8"))) as p:
        out = p.map(job, R, chunksize=4)
    with open(sys.argv[3], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print("so tram ma M/M/c//N (TB T_up) THAP HON cho DES (tat dinh), theo bien the DES")
    print("cau hinh   n | het dong bo | het pha ngau nhien (TB 10) | dong nhat dong bo | TB lech MM vs het_rand")
    for k in ["5 6", "5 9", "5 12", "6 6", "6 9", "6 12", "15 12", "TAT CA"]:
        g = out if k == "TAT CA" else [r for r in out if (r["L_km"] + " " + r["M"]) == k]
        mm = lambda r: float(r["wq_mm"])
        print("%-8s %4d | %4d | %4d | %4d | %+6.1f%%"
              % (k, len(g), sum(mm(r) < float(r["het_dd"]) for r in g),
                 sum(mm(r) < r["het_dd_rand_mean"] for r in g), sum(mm(r) < r["hom_dd"] for r in g),
                 st.mean(100 * (mm(r) - r["het_dd_rand_mean"]) / r["het_dd_rand_mean"] for r in g if r["het_dd_rand_mean"] > 1)))


if __name__ == "__main__":
    main()
