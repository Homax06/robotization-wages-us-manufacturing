"""Regression models (baseline M0, main M1, robustness checks) and guardrail diagnostics.

Dependent variable: ln(real average annual pay), state i, year t.
Primary quantity:   the coefficient on robot exposure (percentage points of employees exposed to robots).
Standard errors:    clustered by state.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera

Y = "ln_wage_real"


@dataclass
class Fit:
    """One fitted model plus everything the guardrails need."""

    row: dict
    result: object | None = None
    data: pd.DataFrame | None = None
    exog: pd.DataFrame | None = None


def _design(df: pd.DataFrame, numeric: list[str], year_fx: bool, state_fx: bool) -> pd.DataFrame:
    x = df[numeric].astype(float).copy()
    if year_fx:
        x = x.join(pd.get_dummies(df["year"].astype(int), prefix="year", drop_first=True, dtype=float))
    if state_fx:
        x = x.join(pd.get_dummies(df["state"], prefix="state", drop_first=True, dtype=float))
    return sm.add_constant(x, has_constant="add")


def fit_model(
    panel: pd.DataFrame,
    name: str,
    description: str,
    robot_col: str,
    covariates: list[str],
    cfg: dict,
    year_fx: bool,
    state_fx: bool = False,
    sample: pd.DataFrame | None = None,
    y: str = Y,
    weights: str | None = None,
) -> Fit:
    """OLS with cluster-robust standard errors. Returns a row for the results table."""
    model_cfg = cfg["model"]
    cluster = model_cfg["cluster_by"]
    base = panel if sample is None else sample
    d = base.dropna(subset=[y, robot_col] + covariates).reset_index(drop=True)

    row = {
        "model": name,
        "description": description,
        "status": "ok",
        "n_obs": len(d),
        "n_states": int(d["state"].nunique()),
        "coef": np.nan, "std_err": np.nan, "t_stat": np.nan, "p_value": np.nan,
        "ci_low": np.nan, "ci_high": np.nan, "pct_change_per_pp": np.nan,
        "adj_r2": np.nan, "rmse": np.nan,
    }
    x = _design(d, [robot_col] + covariates, year_fx, state_fx) if len(d) else None
    df_resid = (len(d) - x.shape[1]) if x is not None else -1
    min_df = int(model_cfg.get("min_df_resid", 2))
    if len(d) == 0 or df_resid < min_df:
        row["status"] = f"skipped: residual df {df_resid} < {min_df}"
        return Fit(row)

    groups = pd.factorize(d[cluster])[0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        # use_t=True: t distribution with G - 1 degrees of freedom (small-sample cluster correction).
        if weights is None:
            res = sm.OLS(d[y], x).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
        else:
            res = sm.WLS(d[y], x, weights=d[weights].astype(float)).fit(
                cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    ci = res.conf_int(alpha=float(model_cfg["alpha"])).loc[robot_col]
    coef = float(res.params[robot_col])
    row.update(
        coef=coef,
        std_err=float(res.bse[robot_col]),
        t_stat=float(res.tvalues[robot_col]),
        p_value=float(res.pvalues[robot_col]),
        ci_low=float(ci.iloc[0]),
        ci_high=float(ci.iloc[1]),
        pct_change_per_pp=100.0 * coef,
        adj_r2=float(res.rsquared_adj),
        rmse=float(np.sqrt(np.mean(np.square(res.resid)))),
    )
    return Fit(row, res, d, x)


def run_models(panel: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, Fit]:
    """Baseline M0, main M1 and robustness checks R1-R7. Returns (results table, M1 fit).

    All specifications except R2 (drops flagged cells) and R7 (drops 2020) use the SAME
    sample: the state-years where real pay, robot exposure and all M1 covariates exist.
    """
    covs = list(cfg["model"]["covariates"])
    year_fx = bool(cfg["model"]["year_effects"])
    common = panel.dropna(subset=[Y, "robot"] + covs).reset_index(drop=True)

    def f(name, desc, **kw):
        kw.setdefault("robot_col", "robot")
        kw.setdefault("covariates", covs)
        kw.setdefault("year_fx", year_fx)
        kw.setdefault("sample", common)
        return fit_model(panel, name, desc, cfg=cfg, **kw)

    fits = [
        f("M0", "Baseline: ln(real wage) on robot exposure only", covariates=[], year_fx=False),
        f("M1", "Main: + ln E, ln F and year effects"),
        f("R1", "Industry-composition-adjusted (demeaned) exposure", robot_col="robot_demeaned"),
        f("R2", "Drop cells flagged (s)", sample=common[~common["exposure_flagged"]]),
        f("R3", "Add state fixed effects", state_fx=True),
    ]
    if "ln_wage_rpp" in common and common["ln_wage_rpp"].notna().all():
        fits.append(f("R4", "Wages deflated by BEA regional price parities", y="ln_wage_rpp"))
    fits += [
        f("R5", "One size control only: ln E", covariates=["ln_employment"]),
        f("R6", "Weighted by manufacturing employment", weights="employment"),
        f("R7", "Exclude 2020 (COVID-19)", sample=common[common["year"] != 2020]),
        # supplementary rows (reported in the text, not in the main table)
        f("S1", "Size as ln E + ln(E/F): same fit as M1, lower VIF", covariates=["ln_employment", "ln_avg_size"]),
    ]
    if "rpp" in common and common["rpp"].notna().all():
        fits.append(f("S2", "ln RPP added as a control", covariates=covs + ["ln_rpp"],
                      sample=common.assign(ln_rpp=np.log(common["rpp"]))))
    table = pd.DataFrame([x.row for x in fits])
    sd = float(common["robot"].std())
    table["pct_change_per_sd"] = 100.0 * (np.exp(table["coef"] * sd) - 1.0)
    return table, fits[1]


def between_and_within(panel: pd.DataFrame, cfg: dict) -> dict:
    """Between-state regression on state means (n = number of states) and the within share of exposure variance."""
    covs = list(cfg["model"]["covariates"])
    common = panel.dropna(subset=[Y, "robot"] + covs)
    means = common.groupby("state")[[Y, "robot"] + covs].mean()
    out = {}
    for name, cols in (("B0", ["robot"]), ("B1", ["robot"] + covs)):
        res = sm.OLS(means[Y], sm.add_constant(means[cols])).fit(cov_type="HC1", use_t=True)
        ci = res.conf_int().loc["robot"]
        out[name] = {"n": len(means), "coef": float(res.params["robot"]), "p_value": float(res.pvalues["robot"]),
                     "ci_low": float(ci.iloc[0]), "ci_high": float(ci.iloc[1]), "adj_r2": float(res.rsquared_adj)}
    r = common["robot"]
    within = r - common.groupby("state")["robot"].transform("mean")
    out["robot_sd_total"] = float(r.std())
    out["robot_sd_within"] = float(within.std())
    out["within_share_of_variance"] = float(within.var() / r.var())
    out["robot_min"], out["robot_max"] = float(r.min()), float(r.max())
    # within R^2 of the state fixed-effects model R3
    y_w = common[Y] - common.groupby("state")[Y].transform("mean")
    x = pd.concat([within, common[covs] - common.groupby("state")[covs].transform("mean"),
                   pd.get_dummies(common["year"], drop_first=True, dtype=float)], axis=1)
    x = x - x.mean()
    res = sm.OLS(y_w, x).fit()
    out["R3_within_r2"] = float(res.rsquared)
    return out


def run_guardrails(m1: Fit, info: dict, panel: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Diagnostics defined in the Methodology Card. They flag problems; they never discard a result."""
    g = cfg["guardrails"]
    mode = info["mode"]
    rows: list[dict] = []

    def add(check, value, criterion, status):
        rows.append({"check": check, "value": value, "criterion": criterion, "status": status})

    if m1.result is None:
        add("Main model M1", "not estimated", "model must be estimated", m1.row["status"])
        return pd.DataFrame(rows)

    res, exog = m1.result, m1.exog
    regressors = ["robot"] + list(cfg["model"]["covariates"])

    # 1) Multicollinearity
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        vifs = {c: float(variance_inflation_factor(exog.values, list(exog.columns).index(c))) for c in regressors}
    worst = max(vifs.values())
    # The guardrail applies to the coefficient of interest; the maximum over the controls is informational.
    add("VIF of robot exposure", round(vifs["robot"], 4), f"< {g['vif_max']}",
        "PASS" if vifs["robot"] < g["vif_max"] else "FLAG")
    add("VIF (max over regressors, informational)", round(worst, 4), f"< {g['vif_max']}",
        "PASS" if worst < g["vif_max"] else "INFO: size controls ln E and ln F are collinear (see S1)")

    # 2) Heteroskedasticity: informational, clustered SEs are always used
    try:
        _, bp_p, _, _ = het_breuschpagan(res.resid, exog)
        status = "PASS" if bp_p > g["breusch_pagan_alpha"] else "FLAG (clustered SE used)"
        add("Breusch-Pagan p-value", round(float(bp_p), 6), f"> {g['breusch_pagan_alpha']}", status)
    except Exception as exc:  # tiny samples can break the auxiliary regression
        add("Breusch-Pagan p-value", "n/a", f"> {g['breusch_pagan_alpha']}", f"not computed ({type(exc).__name__})")

    # 3) Residual normality
    _, jb_p, skew, kurt = jarque_bera(res.resid)
    add("Jarque-Bera p-value", round(float(jb_p), 6), f"> {g['jarque_bera_alpha']}",
        "PASS" if jb_p > g["jarque_bera_alpha"] else "FLAG")

    # 4) Sample coverage
    states_per_year = m1.data.groupby("year")["state"].nunique()
    min_states = int(states_per_year.min())
    need = g["min_states_per_year"] if mode == "full" else g["sample_min_states_per_year"]
    add("Min states per year in M1 sample", min_states, f">= {need}" + ("" if mode == "full" else " (relaxed, sample mode)"),
        "PASS" if min_states >= need else "FLAG")
    add("Share of withheld robot cells", round(float(info["withheld_share"]), 4), f"<= {g['max_withheld_share']}",
        "PASS" if info["withheld_share"] <= g["max_withheld_share"] else "FLAG")
    return pd.DataFrame(rows)


def qq_plot(m1: Fit, path) -> None:
    """Q-Q plot of M1 residuals (visual part of the normality check)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if m1.result is None:
        return
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    stats.probplot(m1.result.resid, dist="norm", plot=ax)
    ax.set_title("Q-Q plot of M1 residuals")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
