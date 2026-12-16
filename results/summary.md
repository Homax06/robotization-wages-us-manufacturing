# Run summary

- Mode: **full**
- Panel rows used: 195 (robot cells read: 196, withheld: 3, flagged (s): 15)
- Decision: REJECT H0 at alpha = 0.05: b1 = -0.0044 (p = 0.0384), i.e. -0.44% change in real wages per +1 percentage point of robot exposure.

## Models

| model | description | status | n_obs | n_states | coef | std_err | t_stat | p_value | ci_low | ci_high | pct_change_per_pp | adj_r2 | rmse | pct_change_per_sd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M0 | Baseline: ln(real wage) on robot exposure only | ok | 192 | 49 | -0.0042 | 0.0021 | -1.9883 | 0.0525 | -0.0084 | 0.0000 | -0.4179 | 0.0441 | 0.1530 | -3.4261 |
| M1 | Main: + ln E, ln F and year effects | ok | 192 | 49 | -0.0044 | 0.0021 | -2.1288 | 0.0384 | -0.0086 | -0.0002 | -0.4400 | 0.3197 | 0.1274 | -3.6038 |
| R1 | Industry-composition-adjusted (demeaned) exposure | ok | 192 | 49 | -0.0053 | 0.0037 | -1.4496 | 0.1537 | -0.0127 | 0.0021 | -0.5340 | 0.3020 | 0.1290 | -4.3567 |
| R2 | Drop cells flagged (s) | ok | 177 | 49 | -0.0046 | 0.0021 | -2.1752 | 0.0346 | -0.0088 | -0.0003 | -0.4573 | 0.3360 | 0.1283 | -3.7427 |
| R3 | Add state fixed effects | ok | 192 | 49 | -0.0000 | 0.0005 | -0.0572 | 0.9546 | -0.0010 | 0.0010 | -0.0029 | 0.9896 | 0.0136 | -0.0240 |
| R4 | Wages deflated by BEA regional price parities | ok | 192 | 49 | -0.0029 | 0.0016 | -1.7727 | 0.0826 | -0.0061 | 0.0004 | -0.2854 | 0.2379 | 0.1006 | -2.3528 |
| R5 | One size control only: ln E | ok | 192 | 49 | -0.0074 | 0.0021 | -3.4722 | 0.0011 | -0.0117 | -0.0031 | -0.7430 | 0.2531 | 0.1338 | -6.0096 |
| R6 | Weighted by manufacturing employment | ok | 192 | 49 | -0.0058 | 0.0025 | -2.3629 | 0.0222 | -0.0108 | -0.0009 | -0.5818 | 0.5124 | 0.1326 | -4.7377 |
| R7 | Exclude 2020 (COVID-19) | ok | 144 | 49 | -0.0051 | 0.0019 | -2.6080 | 0.0121 | -0.0090 | -0.0012 | -0.5055 | 0.3329 | 0.1252 | -4.1290 |
| S1 | Size as ln E + ln(E/F): same fit as M1, lower VIF | ok | 192 | 49 | -0.0044 | 0.0021 | -2.1288 | 0.0384 | -0.0086 | -0.0002 | -0.4400 | 0.3197 | 0.1274 | -3.6038 |
| S2 | ln RPP added as a control | ok | 192 | 49 | -0.0021 | 0.0017 | -1.2462 | 0.2187 | -0.0054 | 0.0013 | -0.2068 | 0.6063 | 0.0966 | -1.7106 |

## Guardrails

| check | value | criterion | status |
|---|---|---|---|
| VIF of robot exposure | 1.5510 | < 10 | PASS |
| VIF (max over regressors, informational) | 16.4888 | < 10 | INFO: size controls ln E and ln F are collinear (see S1) |
| Breusch-Pagan p-value | 0.0000 | > 0.05 | FLAG (clustered SE used) |
| Jarque-Bera p-value | 0.0823 | > 0.05 | PASS |
| Min states per year in M1 sample | 47.0000 | >= 45 | PASS |
| Share of withheld robot cells | 0.0153 | <= 0.1 | PASS |
| Pipeline reproducibility (two runs) | identical | identical result tables | PASS |
