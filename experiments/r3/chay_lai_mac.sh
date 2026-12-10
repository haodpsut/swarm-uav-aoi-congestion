#!/bin/zsh
# Chay lai MOI so cua bai tren Mac voi ma da va tram 0 cong. Chay tu thu muc repo/.
# Pha 1 song song (doc lap), pha 2 cac script doc CSV cua pha 1, pha 3 sinh macro/bang/hinh.
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
LOG=/Users/agentra/Documents/hao/working/paper-lab/hao-paper-2026/iotj-uav-charging-aoi/reviews/r3/mac/chay_lai
cd experiments
P2=(ablation_effect prop1_uniqueness stats_family)
for f in *.py; do
  b=${f%.py}
  case $b in emit_*|make_figures|run_all_r1|chan_doan_*|ablation_effect|prop1_uniqueness|stats_family) continue;; esac
  ( t0=$(date +%s); /usr/bin/python3 $f > $LOG/$b.log 2>&1; echo "pha1 $b rc=$? $(( $(date +%s)-t0 ))s" >> $LOG/tien_do.txt ) &
done
wait
for b in $P2; do t0=$(date +%s); /usr/bin/python3 $b.py > $LOG/$b.log 2>&1; echo "pha2 $b rc=$? $(( $(date +%s)-t0 ))s" >> $LOG/tien_do.txt; done
for b in emit_r1_macros emit_9km_macros emit_param_table make_figures; do /usr/bin/python3 $b.py > $LOG/$b.log 2>&1; echo "pha3 $b rc=$?" >> $LOG/tien_do.txt; done
echo HET >> $LOG/tien_do.txt
