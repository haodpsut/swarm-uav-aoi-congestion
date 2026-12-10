"""Loi chung cho E2/E3/E4 (R4-3, R4-4): DES TOAN HE THONG, AoI do truc tiep tu dau thoi gian.

Gia dinh da cai (doc tu formulation.tex):
  * Giao = thu (ideal backhaul, muc "Delivery semantics"): thoi diem UAV thu cap nhat cua cam
    bien k cung la thoi diem giao.
  * Sinh: Eq (1) chi viet "collects at time tau a packet generated at g". Eq (11) lay dinh = khoang
    tham lai, tuc tuoi sau moi lan thu ve 0, nghia la g = tau (generate-at-will: cam bien lay mau
    moi dung luc UAV toi). Cai dung gia dinh nay: tuoi ngay truoc lan giao i = t_i - t_{i-1}.
  * Thoi gian thu (dwell) da nam trong t_loop; moi lan tham coi nhu tuc thoi tai mot do lech pha.
  * Do lech pha cua cam bien j trong vong: phi_j = j * t_loop / n_g (CACH DEU theo thu tu j).
    Vi chuyen sac luon chen o BIEN vong, khoang tham lai cua moi cam bien (t_loop hoac t_loop+C)
    KHONG phu thuoc phi_j; phi chi doi cac dau thoi gian tuyet doi.
  * Moi UAV: bay n vong (n = round(tau_fly/t_loop) cua solver), bay d/V toi tram duoc gan
    (d = |centroid - tram|, nhu solver), xep hang FIFO cho mot trong c cong cua tram (dung chung
    voi cac UAV khac gan vao do), sac tau_charge (tat dinh hoac mu), bay d/V ve, tuan tra tiep.
    Thoi gian tu luc roi tram toi lan den ke tiep = n*t_loop + 2d/V = T_up,m RIENG cua UAV.
"""
import heapq
import math
import random

import numpy as np


def n_loops_of(states):
    return [max(1, int(round(s["tau_fly"] / s["t_loop"]))) for s in states]


def simulate_system(states, n_sens, sites, ports, assign, V, tau, n_loop=None,
                    service="det", seed=0, init=None, n_cycles=1000, warm_frac=0.1):
    """DES toan he thong. Tra ve dict ket qua theo UAV, theo tram, va mang.

    n_sens[m] : so cam bien cua UAV m.
    init[m]   : (tre_ban_dau, so_vong_con_lai) ; mac dinh (0, n_m) = dong bo, pin day.
    Chan thoi gian = n_cycles * chu ky danh dinh lon nhat; bo warm_frac dau.
    """
    M = len(states)
    nl = list(n_loop) if n_loop is not None else n_loops_of(states)
    tl = [s["t_loop"] for s in states]
    d = [math.dist(states[m]["centroid"], sites[assign[m]]) for m in range(M)]
    tup = [nl[m] * tl[m] + 2.0 * d[m] / V for m in range(M)]
    cyc = max(tup[m] + tau for m in range(M))
    H = n_cycles * cyc
    warm = warm_frac * H
    rng = random.Random(seed)
    init = init or [(0.0, nl[m]) for m in range(M)]

    port_free = [[0.0] * ports[s] for s in range(len(sites))]
    for m in range(M):
        if ports[assign[m]] <= 0:
            raise ValueError("UAV gan vao tram khong co cong")
    segs = [[] for _ in range(M)]          # (bat dau tuan tra, so vong)
    heap = []
    for m in range(M):
        p0, r0 = init[m]
        segs[m].append((p0, r0))
        heapq.heappush(heap, (p0 + r0 * tl[m] + d[m] / V, m))
    waits = [[] for _ in range(M)]          # (thoi diem den, cho)
    exc = [[] for _ in range(M)]            # C = 2d/V + cho + phuc vu
    while heap:
        a, m = heapq.heappop(heap)
        if a > H:
            break
        s = assign[m]
        pf = port_free[s]
        i = min(range(len(pf)), key=pf.__getitem__)
        start = max(a, pf[i])
        svc = tau if service == "det" else rng.expovariate(1.0 / tau)
        pf[i] = start + svc
        back = start + svc + d[m] / V
        if a >= warm:
            waits[m].append(start - a)
            exc[m].append(2.0 * d[m] / V + (start - a) + svc)
        segs[m].append((back, nl[m]))
        heapq.heappush(heap, (back + nl[m] * tl[m] + d[m] / V, m))

    per_uav = []
    for m in range(M):
        starts = np.concatenate([p + np.arange(k) * tl[m] for p, k in segs[m]])
        ng = n_sens[m]
        means, maxs, chg = [], [], []
        for j in range(ng):
            t = starts + j * tl[m] / ng                 # dau thoi gian giao cua cam bien j
            age = np.diff(t)                             # tuoi ngay truoc moi lan giao (g = t)
            end = t[1:]
            sel = (end > warm) & (end <= H)
            a_ = age[sel]
            means.append(float(a_.mean()))
            maxs.append(float(a_.max()))
            c_ = a_[a_ > tl[m] * (1 + 1e-9) + 1e-6]
            chg.append(float(c_.mean()) if len(c_) else float("nan"))
        per_uav.append(dict(
            uav=m, station=assign[m], n_loop=nl[m], t_loop=tl[m], d=d[m], T_up=tup[m],
            n_sens=ng, mean_peak=max(means), mean_peak_min=min(means), max_peak=max(maxs),
            charge_peak_mean=float(np.nanmean(chg)) if ng else float("nan"),
            wait_mean=float(np.mean([w for w in waits[m]])) if waits[m] else float("nan"),
            C_mean=float(np.mean(exc[m])) if exc[m] else float("nan"),
            n_charges=len(waits[m])))
    per_station = []
    for s in range(len(sites)):
        idx = [m for m in range(M) if assign[m] == s]
        if not idx:
            continue
        allw = [w for m in idx for w in waits[m]]
        T = [tup[m] for m in idx]
        mu_T = sum(T) / len(T)
        cv = (math.sqrt(sum((x - mu_T) ** 2 for x in T) / len(T)) / mu_T) if len(T) > 1 else 0.0
        per_station.append(dict(station=s, N=len(idx), c=ports[s], T_up_mean=mu_T, T_up_cv=cv,
                                wait_des=float(np.mean(allw)) if allw else float("nan")))
    return dict(uav=per_uav, station=per_station,
                A_mean=max(u["mean_peak"] for u in per_uav if u["n_sens"]),
                A_max=max(u["max_peak"] for u in per_uav if u["n_sens"]),
                A_chg=max(u["charge_peak_mean"] for u in per_uav if u["n_sens"]),
                horizon=H, warm=warm)


def analytic(states, sites, ports, assign, V, tau, finite_source_wq, n_loop=None):
    """Eq (11) theo UAV (dung Wq cua solver) va bieu thuc trung binh t_loop + E[C]/n."""
    M = len(states)
    nl = list(n_loop) if n_loop is not None else n_loops_of(states)
    out = []
    for s in range(len(sites)):
        idx = [i for i in range(M) if assign[i] == s]
        if not idx:
            continue
        tf = sum(states[i]["tau_fly"] for i in idx) / len(idx)
        tr = sum(2.0 * math.dist(states[i]["centroid"], sites[s]) / V for i in idx) / len(idx)
        w = finite_source_wq(len(idx), ports[s], tf + tr, tau)[0]
        for i in idx:
            dd = 2.0 * math.dist(states[i]["centroid"], sites[s]) / V
            C = dd + w + tau
            out.append(dict(uav=i, station=s, wq_model=w,
                            eq11=states[i]["t_loop"] + C,
                            avg=states[i]["t_loop"] + C / nl[i]))
    return out


def simulate_station(Tups, c, tau, op="det", svc="det", n_cycles=4000, warm_frac=0.1,
                     seed=0, init_delay=None, horizon=None):
    """Chi hang doi cua MOT tram: UAV m van hanh T_up,m (tat dinh hoac mu) roi den sac.
    Dung cho E4 (doi chieu voi mo hinh trung binh cong)."""
    rng = random.Random(seed)
    N = len(Tups)
    cyc = max(Tups) + tau
    H = horizon if horizon is not None else n_cycles * cyc
    warm = warm_frac * H
    pf = [0.0] * c
    heap = []
    for m in range(N):
        d0 = init_delay[m] if init_delay else 0.0
        u = Tups[m] if op == "det" else rng.expovariate(1.0 / Tups[m])
        heapq.heappush(heap, (d0 + u, m))
    ws = []
    while heap:
        a, m = heapq.heappop(heap)
        if a > H:
            break
        i = min(range(c), key=pf.__getitem__)
        start = max(a, pf[i])
        sv = tau if svc == "det" else rng.expovariate(1.0 / tau)
        pf[i] = start + sv
        if a >= warm:
            ws.append(start - a)
        u = Tups[m] if op == "det" else rng.expovariate(1.0 / Tups[m])
        heapq.heappush(heap, (start + sv + u, m))
    return float(np.mean(ws)) if ws else float("nan")
