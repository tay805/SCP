# SCP: Shortening Connected Plans

Code, protocols and result files for the paper
"SCP: Shortening Connected Plans for Labeled Connected Multi-Agent Path Finding"
by Tawseef Ahmed Teli.

SCP takes a legal connected plan for labeled connected multi-agent path finding
and shortens it, keeping every step legal and the team connected. It is run on
the public CODM* benchmark and compared with the CODM, CODM-BIDIR and CODM-OPT
solvers of the CODM* repository.

No path of the authors' machine appears in this repository. Scripts read the
location of the repository from the environment variable `SCP_ROOT`, and in
stored logs the original locations are replaced by `<SCP_ROOT>` and `<TMPDIR>`.

## Contents

| Folder | What it holds |
|---|---|
| `shorten/` | SCP itself (`fast_frozen.cpp`, `fast_f_frozen.inc`), earlier versions, runners, the plan validator, analysis and figure scripts |
| `matched/` | Build and run scripts for the CODM* solvers on the same machine, their analysis, and the 50- and 100-robot benchmark instances (`data/`) |
| `protocols/` | The test rules, written before each test was run |
| `out/` | Raw result rows (`*.jsonl`), run logs, validator output and analysis output |
| `figures/` | The six figures of the paper as PDF files, and the per-instance data behind Figures 3 to 6 |
| `third_party/codm_star/` | Unchanged copy of the CODM* code at commit `ba95b9457a38c2ad7cfa1d65e79c769bbbe19ea0` (MIT licence, see its `LICENSE`) |

The stored plans (about 240 MB) are not in this repository. They are archived at
https://doi.org/10.5281/zenodo.25442373 under the Creative Commons Attribution 4.0
International licence; unpack that archive into `out/`.

The protocol files were written while the code lived in a folder called
`experiments/explore/`. Where they say `experiments/explore/`, read the root of
this repository.

## Names used in files

The paper uses descriptive names; the files use short labels.

| Label | Meaning |
|---|---|
| `F` | SCP, the method of the paper |
| `B0` | the starting plan (rally-sort-disperse construction) |
| `B1` | the starting plan after clean-up only |
| `B2` | an earlier version of the method that uses small windows only |
| `parallel_range4` | the map the paper calls "rooms" |
| `SHORTEN`, `ROBUST`, `FAST`, `REVIVE`, `MATCHED`, `MATCHED100` | the tests, in the order they were run; each has a file in `protocols/` |
| `part` `s0_c600` | seed 0, 600 s CPU cap (likewise `s1_c60` and so on) |
| `mk` | plan length in steps; `LB` is the lower bound |

## Build

SCP is one C++17 program with no dependencies:

```sh
export SCP_ROOT=<path to this repository>
cd "$SCP_ROOT/shorten"
clang++ -O2 -Wformat -std=c++17 -o fast_frozen fast_frozen.cpp
shasum -a 256 fast_frozen
```

With Apple clang 17.0.0 on macOS (arm64) the binary has SHA-256
`9f0e2b02d5cade99ca8f62354e95c9ee41f197d98304f6ef0c6de42f2b54a800`, the value
recorded in `out/fast_freeze.txt` before the test runs. `run_revive.sh` and
`run_fast_test.sh` refuse to run with a different hash; with another compiler,
edit that check.

The CODM* solvers need Boost 1.86, which is not included. `matched/build.sh`
expects it at `third_party/boost_1_86_0/boost-1.86.0`; see
`protocols/MATCHED_PROTOCOL.md` for how the solvers were built.

## Check the paper's numbers without running a solver

Everything below reads the stored rows in `out/` and needs only Python 3
(standard library). Each command reproduces the stored file byte for byte.

```sh
cd "$SCP_ROOT"
python3 shorten/analyze_revive.py out          | cmp - out/revive_analysis.txt
python3 shorten/analyze_fast.py out            | cmp - out/fast_analysis.txt
python3 matched/analyze_matched.py out         | cmp - out/matched_analysis.txt
python3 matched/analyze_matched100.py out      | cmp - out/matched100_analysis.txt
python3 shorten/analyze_robust.py out          | cmp - out/robust_analysis.txt
python3 shorten/analyze_shorten.py out/shorten_results.jsonl out/shorten_results_rerun.jsonl | cmp - out/shorten_analysis.txt
python3 shorten/figure_data.py out figures
```

The last command rewrites `figures/figure_data.json` and `figures/figure_summary.txt`.
The plots of Figures 3 to 6 are drawn from that data: `python3 shorten/figure_tex.py figures`
writes `figures/figure_shares.txt` and one LaTeX (pgfplots) source per plot, from which
the PDF files were compiled.

Where each result of the paper comes from:

| In the paper | File |
|---|---|
| Comparison with the CODM solvers, 50 robots | `out/matched_analysis.txt` |
| Comparison with the CODM solvers, 100 robots | `out/matched100_analysis.txt` |
| Ratio to the lower bound, 50 and 150 robots, seeds, 60 s against 600 s | `out/revive_analysis.txt` |
| Ratio to the lower bound, 100, 200 and 300 robots | `out/fast_analysis.txt` |
| Earlier windows-only version | `out/shorten_analysis.txt`, `out/robust_analysis.txt` |
| Figures 3 to 6 | `figures/fig3_pairs.pdf` to `figures/fig6_shares.pdf`; data in `figures/figure_data.json`, `figures/figure_summary.txt`, `figures/figure_shares.txt` |
| Settings of SCP, fixed before the tests | `out/fast_freeze.txt` |

## Run the tests again

```sh
export SCP_ROOT=<path to this repository>
sh "$SCP_ROOT/shorten/run_revive.sh"      # 50 robots (3 seeds, 60 s; seed 0, 600 s) and 150 robots
sh "$SCP_ROOT/shorten/run_fast_test.sh"   # 100, 200 and 300 robots, 600 s
sh "$SCP_ROOT/matched/build.sh"           # CODM* solvers
sh "$SCP_ROOT/matched/run_main.sh"        # CODM* solvers, 50 robots
sh "$SCP_ROOT/matched/run_main100.sh"     # CODM* solvers, 100 robots
```

The runners append to the files in `out/`; move the stored files away first if
you want a clean comparison. Caps are in CPU time, so plan lengths can differ
between machines.

## Benchmark instances

The instances are those of the CODM* repository
(https://github.com/VictorienDesbois/codm_star, MIT licence). The 50- and
100-robot instances and the eight map graphs are stored in `matched/data/`,
with SHA-256 values in `MANIFEST.txt` and `MANIFEST100.txt`. The SCP runners
download every instance, at all sizes, from the branch `main` of that
repository at run time, as they did for the paper. When this repository was
prepared, `main` was the commit the paper cites. To download from that commit
whatever `main` becomes, run `sh pin_instances.sh` once; it changes two scripts
whose hashes are in the freeze record, and says so.

## Licence

The code of this repository is under the MIT licence (`LICENSE`).
`third_party/codm_star/` and the benchmark instances are by the CODM* authors
and under their MIT licence. `out/shorten_published.json` is an extract of the
public logs of the CODM* repository.

## Citation

Tawseef Ahmed Teli. SCP: Shortening Connected Plans for Labeled Connected
Multi-Agent Path Finding. Manuscript, 2026.
