# Scripts behind the December 2026 effectiveness reports

## Inputs and folders

| Variable | Default | Holds |
|---|---|---|
| `TURBULENCE_DATA_DIR` | `../data` (next to this folder, git-ignored) | frozen inputs: `signal_canonical.parquet` and `prices/*.parquet` |
| `TURBULENCE_WORK_DIR` | `../data/work` | logs and intermediate files; created if missing |

The defaults are relative to the script files, so nothing depends on a temporary folder. `TURBULENCE_DATA_DIR` is also the variable the `turbulence` CLI uses. If your shell points it at live data, unset it first, or the C1 and C2 scripts will look for `signal_canonical.parquet` there and stop.

The prices are a yfinance snapshot ending 2026-12-24. A new download will not match exactly, because adjusted prices are restated.

## Empirical set (C1, C2 and the merged `3_empirical_report.md`)

Run from this folder, in this order. It takes about 6 minutes with up to three processes. Nothing downloads data.

```bash
source ../../../../.venv/bin/activate
unset TURBULENCE_DATA_DIR TURBULENCE_WORK_DIR
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
K=../data/work; mkdir -p $K

# 1. GARCH forecasts; every later C1 step reads both files
python C1_garch.py 252  > $K/garch252.txt
python C1_garch.py 1000 > $K/garch1000.txt

# 2. C1 tables; C1_figures.py reads the main_*.txt logs, so keep these names
python C1_main.py 2009-24 > $K/main_2009-24.txt &
for s in 2025-26 2025 2026; do python C1_main.py $s > $K/main_$s.txt; done
python C1_labels.py  > $K/labels.txt     # writes the event tables used by C1_extra and C1_figures
python C1_explore.py > $K/explore.txt    # writes leadlag.pkl used by C1_figures
python C1_size.py    > $K/size.txt
python C1_extra.py   > $K/extra.txt
python C1_verify.py  > $K/verify.txt     # second method, shares no code with C1_lib
wait

# 3. C2 tables
python C2_position.py  > $K/C2_position.txt
python C2_behaviour.py > $K/C2_behaviour.txt
python C2_robust.py    > $K/C2_robust.txt     # writes grid.parquet used by C2_figures

# 4. Figures (overwrites ../figures/C1_*.png and C2_*.png)
python C1_figures.py
python C2_figures.py

# 5. Merge checks behind 3_empirical_report.md
python C_merge_checks.py > $K/merge.txt

# 6. Does SPY's odd close on 2026-06-26 matter? Rebuild the signal on patched prices and compare
python C_merge_checks.py patch
TURBULENCE_DATA_DIR=$(realpath $K/patched) python build_signal.py $(realpath $K/patched)/signal_canonical.parquet
PATCH_DIR=$(realpath $K/patched) python C_merge_checks.py close > $K/merge_close.txt
```

### Numbers to check against

| Log | Line | Expected |
|---|---|---|
| `main_2025-26.txt` | A, `composite` | 0.59, 0.69, 0.67, 0.62 |
| `main_2025-26.txt` | D, `VIX+comp vs VIX` (QLIKE) | -5.7%, -10.9%, -10.2%, -8.0% |
| `main_2009-24.txt` | A, `composite` / `VIX`, 5 days | 0.49 / 0.80 |
| `C2_position.txt` | `SPY 2025-26 mid open` | -0.0515 [-0.1151, +0.0070]; Sharpe -0.228 |
| `merge.txt` | rederive, 2025-26 gap | -5.1 [-11.4, +0.4]; Sharpe -0.23 [-0.78, +0.21] |
| `merge.txt` | filter | 485 changes, 466 and 19 |

Random seeds are fixed, so the logs repeat exactly with the same package versions.

## Rebuilding the frozen signal

`signal_canonical.parquet` came from `build_signal.py`, which calls the repository's own functions. To rebuild it into another file:

```bash
TURBULENCE_DATA_DIR=$(realpath ../data) python build_signal.py /path/to/new_signal.parquet
```

## Other scripts in this folder

- `A1_*`, `A2_*` (design and implementation audits): need `TURBULENCE_DATA_DIR` set. Each file's docstring gives its arguments.
- `B1_*`, `B2_*` (literature checks): run with no arguments; they use the same `TURBULENCE_DATA_DIR` default.
