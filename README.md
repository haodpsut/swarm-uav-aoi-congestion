# Congestion-Aware Joint Charging-Station Placement, Capacity, and Swarm-UAV Trajectory Design for Age-Optimal Data Collection

Reference implementation for a study on keeping Internet of Things data
fresh with a swarm of energy-limited UAVs that recharge at a small number of
shared, multi-port charging stations.

**Author:** Phuc Hao Do (CAIRA, Da Nang Architecture University) · haodp.ai@gmail.com
**Repository:** https://github.com/haodpsut/swarm-uav-aoi-congestion

---

## Summary

A UAV swarm can keep sensor data fresh, but the UAVs must recharge, and with only
a few charging stations those stations become a **contended resource**: UAVs that
arrive together compete for a limited number of ports and wait, which inflates the
Age of Information (AoI). This work jointly designs **where to place stations**,
**how many ports each gets**, **how the swarm flies**, and **which UAV charges
where**, to minimize the network peak AoI.

Two ideas carry the paper:

1. **The charging system is a closed queue.** Because only `M` UAVs exist, the
   station is a **finite-source (machine-repair) queue `M/M/c//N`**, not an open
   `M/M/c`. A discrete-event simulation confirms the finite-source model within
   about 4%, while the open `M/M/c` overpredicts the wait by about 6x and would
   distort the design (it even produces a spurious placement crossover).
2. **Two structural results.**
   - *Congestion threshold:* peak AoI is **non-monotone in the swarm size** (a
     U-shape); beyond an optimal size `M*` extra UAVs only add charging
     congestion. `M*` grows with the charging capacity (a provisioning law).
   - *Placement inversion:* under contention the AoI-optimal placement is
     **traffic-driven** (it balances queue load), not coverage-driven
     (minimum detour). The coverage-optimal placement is provably suboptimal.

A block-coordinate solver with a **GPU close-enough-TSP trajectory optimizer**
realizes the gains. With recharge reachability enforced for every method (two
stations allow up to a 6 km field), it reduces peak AoI by 4.1% to 5.8% against a
single pooled station and by 11.7% to 14.6% against a coverage-optimal placement
under the analytic model; a full-system simulation gives smaller gains, 2.6% to 7.1%
and 4.4% to 8.5%. Larger fields are studied under assumed reachability.

## Repository layout

```
src/
  queue_model.py       finite-source (machine-repair) queue Wq; retired open M/M/c
  energy.py            rotary-wing propulsion power (Zeng 2019)
  comms.py             air-to-ground line-of-sight rate and collection dwell
  field.py             sensor field, k-means sub-fields, NN + 2-opt patrol
  scenario.py          physical per-UAV cycle (SI units)
  trajectory.py        GPU differentiable CETSP hover-tour optimizer (PyTorch)
  solver.py            block-coordinate joint solver + baselines
experiments/
  des_validation.py    validates the queue model against a discrete-event sim
  validate_prop1_phys.py   Proposition 1 (congestion threshold + provisioning)
  prop2_placement.py   Proposition 2 (placement inversion)
  joint_solver.py      joint solver vs baselines: crossover sweep + ablation
  make_figures.py      renders all result figures from the CSVs
  r3/                  third-revision experiments and their table emitters
  r4/count_loop_overrun.py  loops longer than one charge (Supplementary S-VII)
results/               CSV outputs and figures from the RTX 4090 run
```

## Reproducing the results

All numbers of the current manuscript were generated on one machine (Apple M5,
CPU only, PyTorch 2.8.0, Python 3.9.6). The CETSP trajectory optimizer uses a GPU
when one is available and falls back to the CPU otherwise. Seeds are fixed, so runs
are deterministic; across platforms the last digits may differ.

```bash
conda env create -f environment.yml
conda activate swarm-uav-aoi

# every experiment of the paper, then the LaTeX tables, macros and figures
zsh experiments/r3/chay_lai_mac.sh

# third-revision experiments (feasibility, full-system simulation, port scarcity, ...)
# one command per script, listed in experiments/r3/README.md

# loops longer than one charge (Supplementary S-VII), a few minutes on a CPU
python3 experiments/r4/count_loop_overrun.py
```

The LaTeX tables and macros the manuscript reads are written to `results/tables/`,
and the figures to `results/*.pdf`. The manuscript itself is not part of this
repository.

### GPU note

On a CUDA machine, install the PyTorch build that matches the NVIDIA driver if the
default wheel reports a driver mismatch, for example:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cu124
```

## License

Research code released for reproducibility. Please cite the paper if you use it.
