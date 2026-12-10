# Round-3 revision experiments (IoT-70170, December 2026)

All numbers of the round-3 manuscript were regenerated on one machine (Apple M5, CPU only,
PyTorch 2.8.0, Python 3.9.6) after fixing `src/solver.py` so that a port split may give zero
ports to a site (a closed site), as the paper states in Section V-D.

| script | what it measures | output (results/r3/) |
|---|---|---|
| `chay_lai_mac.sh` | re-runs every experiment of the paper with the fixed solver | results/*.csv, tables, figures |
| `e0_nloop.py` | loops per charge with the real CETSP | e0_nloop.csv |
| `e1b_kha_thi_so_cap.py` | reachability-feasible seeds of every method, paired gains | e1b_kha_thi*.csv |
| `e2_des_aoi.py` (+ `des_aoi_core.py`) | full-system simulation, AoI from delivery timestamps | e2_des_aoi_*.csv |
| `e3_phase.py` | sensitivity to the initial phase | e3_phase.csv |
| `e4_hetero.py`, `e4b_tach_nguyen_nhan.py` | error of aggregating unequal operating times | e4*.csv |
| `e5_port_scarce.py`, `e5b_doi_chung.py` | fixed port budget, fixed K, all methods; control C=M | e5*.csv |
| `emit_*.py` | generate the LaTeX tables and macros from the CSVs | paper tables |

Each script takes the `src` path as its first argument, e.g.
`OMP_NUM_THREADS=1 python3 e2_des_aoi.py ../../src e2_des_aoi`.
