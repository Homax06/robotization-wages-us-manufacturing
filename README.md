# Robotization and Wages in the US Manufacturing Industry

**Authors:** Nursultan Abukhanov ([@Homax06](https://github.com/Homax06)) · Aruna Zhakipova ([@zhakipovaaruna125-cpu](https://github.com/zhakipovaaruna125-cpu))

Course project, *Research Methods*. Final paper: [paper/Robotization_Wages_final.pdf](paper/Robotization_Wages_final.pdf) (4-page IEEE conference format, LaTeX source in [paper/](paper/)). Study design: [Methodology Passport Card](docs/Methodology_Card.pdf). Formal model: [docs/domain_model.md](docs/domain_model.md). Analysis notebook: [notebooks/01_data_analysis.ipynb](notebooks/01_data_analysis.ipynb).

## Reproduce the paper with one command

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.reproduce
```

This runs the regressions, the 1,000-replicate cluster bootstrap, the processing of the bootstrap log, and writes every table and figure of the paper (about 30 s on a laptop, no GPU, no internet needed: all raw data are in `data/raw/`).

| Paper element | File produced by `python -m src.reproduce` |
|---|---|
| Fig. 1 pipeline and sample flow | `reports/figures/fig0_pipeline.pdf`, `results/sample_flow.json` |
| Table II descriptive statistics | `reports/tables/table_descriptive.csv` |
| Fig. 2 pay vs exposure | `reports/figures/fig1_wage_vs_exposure.pdf` |
| Table III all specifications | `reports/tables/table_results.csv`, `reports/tables/table_results.tex`, `results/results_table.csv` |
| Fig. 3 specification curve | `reports/figures/fig2_coefficients.pdf` |
| Fig. 4 bootstrap | `reports/figures/fig3_bootstrap.pdf`, `data/raw/test_run.jsonl` (raw log, 2,000 records) |
| Within-state variance, between regression B1 | `results/between_within.json` |
| Diagnostics (VIF, BP, JB) | `results/guardrails.csv` |
| Run log (versions, input hashes) | `results/run.log`, `data/raw/test_run_meta.json` |

Docker alternative: `docker build -t robots-wages . && docker run --rm -v "$(pwd)/reports:/app/reports" -v "$(pwd)/results:/app/results" robots-wages`.

Tests: `python -m pytest` (smoke test on the 10-row synthetic sample in `data/sample/` plus unit tests).

## Overview

**Research questions.** RQ1: Is a higher share of manufacturing employees exposed to robots in a US state associated with a different level of real manufacturing pay? RQ2: Does the association persist under alternative specifications, in particular after accounting for state price levels and stable differences between states?

| | |
|---|---|
| Unit, period | US state × year, 2018–2021, manufacturing (NAICS 31–33), private |
| Sample flow | 49 states × 4 = 196 robot cells − 1 without QCEW pay (Alaska 2020) − 3 withheld by Census (Alaska 2018, Montana 2018, New Mexico 2021) = **192 state-years** |
| Exposure (X) | % of manufacturing employees in plants that use robots (Census ASM robotics tables) |
| Outcome (Y) | ln real average annual pay (BLS QCEW, CPI-U, 2021 US$) |
| Main model M1 | Y on X + ln employment + ln establishments + year effects (pre-specified in the Methodology Card) |
| Inference | OLS, SE clustered by state, t distribution with G − 1 = 48 df; pairs cluster bootstrap, B = 1000, seed 42 |

## Results

| Model | % change in real pay per +1 pp | 95% CI | p | % per SD (8.3 pp) | n |
|---|---|---|---|---|---|
| M0 baseline, no controls | −0.42 | [−0.84, 0.00] | 0.052 | −3.4 | 192 |
| **M1 main** | **−0.44** | **[−0.86, −0.02]** | **0.038** | **−3.6** | 192 |
| R1 industry-adjusted exposure | −0.53 | [−1.27, 0.21] | 0.154 | −4.4 | 192 |
| R2 without "(s)" cells | −0.46 | [−0.88, −0.03] | 0.035 | −3.7 | 177 |
| R3 state fixed effects | 0.00 | [−0.10, 0.10] | 0.955 | 0.0 | 192 |
| R4 deflated by BEA regional price parities | −0.29 | [−0.61, 0.04] | 0.083 | −2.4 | 192 |
| R5 one size control (ln E) | −0.74 | [−1.17, −0.31] | 0.001 | −6.0 | 192 |
| R6 employment-weighted | −0.58 | [−1.08, −0.09] | 0.022 | −4.7 | 192 |
| R7 without 2020 | −0.51 | [−0.90, −0.12] | 0.012 | −4.1 | 144 |
| B1 between states (state means) | −0.54 | [−1.09, 0.00] | 0.052 | −4.4 | 49 |

Bootstrap 95% CI: M1 [−0.87, −0.04], M0 [−0.83, −0.02]; 98% of the M1 replicates are negative. Supplementary: size as ln E + ln(E/F) gives exactly the M1 estimate with max VIF 1.69 (S1); ln RPP as a control gives −0.21% (p = 0.22, S2). Only 20% of the variance of exposure is within states.

**Interpretation.** Weak evidence of a small negative association between robot exposure and real pay across states (≈ −3.6% per SD of exposure). It keeps its sign across specifications but is not robust to state price levels (R4) and is zero within states (R3). It is an association, not a causal effect.

### Guardrails

| Check | Value | Criterion | Status |
|---|---|---|---|
| VIF of robot exposure | 1.55 | < 10 | PASS |
| VIF max over regressors | 16.5 | informational | ln E and ln F correlated (r = 0.95); S1 removes it without changing β₁ |
| Breusch–Pagan p | < 0.001 | > 0.05 | FLAG → clustered SE are used |
| Jarque–Bera p | 0.082 | > 0.05 | PASS |
| Min states per year | 47 | ≥ 45 | PASS |
| Withheld robot cells | 1.5% | ≤ 10% | PASS |
| Bootstrap error rate | 0% | ≤ 5% | PASS |
| Two runs identical | identical | identical | PASS |

## Changes after peer review (Task 5)

- Sample flow written out and identical sample (192) for all models except R2/R7; R1 previously had 193 rows.
- New checks: regional price parities (R4, S2), one size control (R5, S1), employment weights (R6), no 2020 (R7), between regression (B1), within-state variance share.
- Effects reported per SD; t(48) small-sample reference; warm-up replicates removed from the bootstrap (`n_warmup: 0`).
- VIF guardrail restated for the coefficient of interest; causal wording removed; exposure and pay measures defined.

## Repository structure

```
.
├── README.md
├── LICENSE                     MIT
├── config.yaml                 all parameters: years, sector, paths, model, guardrails, bootstrap, seed
├── requirements.txt            exact package versions (Python 3.13)
├── Dockerfile                  reproducible environment (runs src.reproduce)
├── paper/                      final paper: PDF + LaTeX source (main.tex, refs.bib, figures/)
├── src/
│   ├── reproduce.py            ONE command for every table and figure of the paper
│   ├── main.py                 regression pipeline: python -m src.main
│   ├── load_data.py            reads ASM robots, QCEW pay, CPI, BEA RPP; builds the panel and sample flow
│   ├── analysis.py             M0, M1, R1–R7, S1–S2, between regression B1, guardrails
│   ├── collector.py            cluster bootstrap, JSONL logging, error tracking
│   ├── process_data.py         bootstrap log processing and descriptive statistics
│   ├── paper_figures.py        Figs. 1–4 and Tables II–III of the paper
│   ├── visualize.py            same figures, called from the notebook
│   ├── config.py, states.py    helpers
├── tests/                      unit and integration tests (python -m pytest)
├── data/
│   ├── raw/                    public raw data (ASM xlsx, QCEW CSVs, CPI-U, BEA RPP) + bootstrap log
│   ├── processed/              panel, cleaned bootstrap log, metrics, descriptive statistics
│   └── sample/                 10-row synthetic files for the smoke test
├── results/                    model table, guardrails, sample flow, between/within, run log
├── reports/figures, tables/    paper figures (.pdf + 300 DPI .png) and tables
├── notebooks/01_data_analysis.ipynb
└── docs/                       Methodology Card, domain model
```

## Data sources

- U.S. Census Bureau, Annual Survey of Manufactures: Industrial Robotic Equipment 2018–2021 (experimental data product).
- U.S. Bureau of Labor Statistics, Quarterly Census of Employment and Wages, annual averages.
- U.S. Bureau of Labor Statistics, CPI-U annual averages.
- U.S. Bureau of Economic Analysis, Regional Price Parities by state (SARPP, line 1 "All items").

Download links and dates: [data/README.md](data/README.md).

## Citation

```bibtex
@misc{abukhanov_zhakipova_2026_robotization,
  author = {Abukhanov, Nursultan and Zhakipova, Aruna},
  title  = {Robotization and Wages in the {US} Manufacturing Industry},
  year   = {2026},
  howpublished = {\url{https://github.com/Homax06/robotization-wages-us-manufacturing}},
  note   = {Course project, Research Methods}
}
```

## License

[MIT](LICENSE) © 2026 Nursultan Abukhanov and Aruna Zhakipova
