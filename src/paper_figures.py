"""Figures and tables of the paper, generated from the pipeline outputs.

    python -m src.paper_figures --config config.yaml

Reads results/results_table.csv, results/between_within.json, data/processed/panel.csv and
data/processed/benchmark_clean.csv, and writes into reports/figures/ and reports/tables/:

* fig0_pipeline.pdf           data and analysis pipeline (Fig. 1 of the paper)
* fig1_wage_vs_exposure.pdf   real pay vs robot exposure with the M0 fit (Fig. 2)
* fig2_coefficients.pdf       forest plot of all specifications (Fig. 3)
* fig3_bootstrap.pdf          bootstrap distribution of the robot coefficient (Fig. 4)
* table_results.tex / .csv    Table III of the paper
* table_descriptive.csv       Table II of the paper
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from .config import load_config, resolve  # noqa: E402

BLUE, ORANGE, GREY, RED = "#1f5f99", "#d9822b", "#6b6b6b", "#b22222"
MAIN_ROWS = ["M0", "M1", "R1", "R2", "R3", "R4", "R5", "R6", "R7"]
LABELS = {
    "M0": "M0 baseline (no controls)",
    "M1": "M1 main model",
    "R1": "R1 industry-adjusted exposure",
    "R2": "R2 drop unreliable (s) cells",
    "R3": "R3 state fixed effects",
    "R4": "R4 regional price parities",
    "R5": "R5 one size control (ln E)",
    "R6": "R6 employment-weighted",
    "R7": "R7 excluding 2020",
    "B1": "B1 between states (n = 49)",
}


def _style() -> None:
    plt.rcParams.update({
        "font.family": "serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
        "legend.fontsize": 6.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight", "pdf.fonttype": 42,
    })


def _save(fig, out: Path, name: str) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.pdf")
    fig.savefig(out / f"{name}.png", dpi=300)
    plt.close(fig)
    return out / f"{name}.pdf"


def fig_pipeline(flow: dict) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.25, 7)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#eef3f8"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=fc, ec=BLUE, lw=0.8))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=0.7, color=GREY))

    srcs = ["Census ASM\nrobots", "BLS QCEW\npay, E, F", "BLS CPI-U\nnational", "BEA RPP\nstate prices"]
    for k, t in enumerate(srcs):
        box(0.1 + k * 2.5, 5.6, 2.2, 1.1, t)
        arrow(1.2 + k * 2.5, 5.55, 5.0, 4.75)
    box(1.2, 3.6, 7.6, 1.1,
        f"{flow['robot_cells']} cells $-$ {len(flow['robot_cells_without_wages'])} no pay "
        f"$-$ {len(flow['withheld_cells'])} withheld\n= {flow['regression_rows']} state-years (49 states)",
        fc="#fdf1e4")
    arrow(3.0, 3.55, 2.6, 2.75)
    arrow(7.0, 3.55, 7.4, 2.75)
    box(0.1, 1.6, 5.0, 1.1, "OLS: M0, M1, R1$-$R7, B1\nclustered SE, $t$ with 48 df")
    box(5.6, 1.6, 4.3, 1.1, "Cluster bootstrap\nB = 1000, seed 42")
    arrow(2.5, 1.55, 4.6, 0.95)
    arrow(7.5, 1.55, 5.4, 0.95)
    box(1.5, 0.0, 7.0, 0.9, "$\\hat\\beta_1$, CI, $p$, per-SD effect, tables, figures", fc="#e9f5e9")
    return fig


def fig_scatter(panel: pd.DataFrame, bench: pd.DataFrame | None) -> plt.Figure:
    d = panel.dropna(subset=["robot", "real_pay"])
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    colors = {2018: "#1f5f99", 2019: "#4f9a94", 2020: "#d9822b", 2021: "#8a5a9b"}
    for yr, g in d.groupby("year"):
        ax.scatter(g["robot"], g["real_pay"] / 1000, s=9, alpha=0.75, color=colors.get(int(yr), GREY),
                   label=str(int(yr)), edgecolors="none")
    res = sm.OLS(np.log(d["real_pay"]), sm.add_constant(d["robot"])).fit()
    xs = np.linspace(d["robot"].min(), d["robot"].max(), 100)
    ax.plot(xs, np.exp(res.params["const"] + res.params["robot"] * xs) / 1000, "k--", lw=1, label="M0 fit")
    if bench is not None and "intercept" in bench.columns:
        pass
    ax.set_yscale("log")
    ax.set_yticks([50, 60, 70, 80, 100, 120])
    ax.set_yticklabels(["50", "60", "70", "80", "100", "120"])
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Employees exposed to robots (%)")
    ax.set_ylabel("Real avg. annual pay (2021 US\\$, k)")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.13), frameon=False, handletextpad=0.2,
              columnspacing=0.8)
    return fig


def fig_forest(table: pd.DataFrame, between: dict) -> plt.Figure:
    rows = table.set_index("model").loc[[m for m in MAIN_ROWS if m in set(table["model"])]]
    items = [(LABELS[m], 100 * r["coef"], 100 * r["ci_low"], 100 * r["ci_high"], r["p_value"]) for m, r in rows.iterrows()]
    b = between["B1"]
    items.append((LABELS["B1"], 100 * b["coef"], 100 * b["ci_low"], 100 * b["ci_high"], b["p_value"]))
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    for k, (lab, c, lo, hi, p) in enumerate(items):
        y = len(items) - 1 - k
        col = BLUE if lab.startswith("M1") else (ORANGE if p >= 0.05 else GREY)
        ax.errorbar(c, y, xerr=[[c - lo], [hi - c]], fmt="o", ms=3.5, color=col, capsize=2, lw=1)
        ax.text(1.05, y, f"p={p:.3f}", va="center", fontsize=6, transform=ax.get_yaxis_transform())
    ax.axvline(0, color=RED, ls="--", lw=0.8)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([i[0] for i in items][::-1])
    ax.set_xlabel("% change in real pay per +1 pp exposure (95% CI)")
    return fig


def fig_bootstrap(bench: pd.DataFrame) -> plt.Figure:
    ok = bench[(bench.get("phase", "benchmark") == "benchmark") & (bench["status"] == "ok")]
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    bins = np.linspace(-1.3, 0.5, 37)
    for m, col in (("M0", ORANGE), ("M1", BLUE)):
        c = 100 * ok.loc[ok["model"] == m, "coef_robot"]
        lo, hi = c.quantile(0.025), c.quantile(0.975)
        share = (c < 0).mean() * 100
        ax.hist(c, bins=bins, alpha=0.55, color=col,
                label=f"{m}: CI [{lo:.2f}, {hi:.2f}], {share:.0f}% < 0")
    ax.axvline(0, color=RED, ls="--", lw=0.8, label="No effect")
    ax.set_xlabel("Bootstrap estimate, % per pp")
    ax.set_ylabel("Replicates")
    ax.legend(frameon=False, loc="upper left", fontsize=6)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.35)
    return fig


def tables(panel: pd.DataFrame, table: pd.DataFrame, between: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    cols = ["model", "description", "n_obs", "coef", "ci_low", "ci_high", "p_value", "adj_r2", "rmse",
            "pct_change_per_sd"]
    t = table[cols].copy()
    for c in ("coef", "ci_low", "ci_high"):
        t[c] = 100 * t[c]
    b = between["B1"]
    t.loc[len(t)] = {"model": "B1", "description": "Between: state means, n = 49 (HC1 SE)", "n_obs": b["n"],
                     "coef": 100 * b["coef"], "ci_low": 100 * b["ci_low"], "ci_high": 100 * b["ci_high"],
                     "p_value": b["p_value"], "adj_r2": b["adj_r2"], "rmse": np.nan,
                     "pct_change_per_sd": 100 * (np.exp(b["coef"] * between["robot_sd_total"]) - 1)}
    t.round(4).to_csv(out / "table_results.csv", index=False)
    lines = []
    for _, r in t[t["model"].isin(MAIN_ROWS + ["B1"])].iterrows():
        bold = r["model"] == "M1"
        cell = lambda v, f: ("\\textbf{" + f.format(v) + "}") if bold else f.format(v)  # noqa: E731
        coef = 0.0 if abs(r["coef"]) < 0.005 else r["coef"]
        sd = 0.0 if abs(r["pct_change_per_sd"]) < 0.05 else r["pct_change_per_sd"]
        lines.append(f"{r['model']} & {cell(coef, '${:.2f}$')} & $[{r['ci_low']:.2f},\\ {r['ci_high']:.2f}]$ & "
                     f"{cell(r['p_value'], '{:.3f}')} & ${sd:.1f}$ & {int(r['n_obs'])} \\\\")
    (out / "table_results.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    d = panel.dropna(subset=["robot"])
    desc = pd.DataFrame({
        "Robot exposure (%)": d["robot"], "Real pay (2021 US$, k)": d["real_pay"] / 1000,
        "Employment (k persons)": d["employment"] / 1000, "Establishments (k)": d["establishments"] / 1000,
        "RPP (US = 100)": d["rpp"] if "rpp" in d else np.nan,
    }).describe().T[["mean", "std", "50%", "min", "max"]]
    desc.round(1).to_csv(out / "table_descriptive.csv")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate the figures and tables of the paper")
    ap.add_argument("--config", default="config.yaml")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    res_dir = resolve(cfg, cfg["output"]["dir"])
    panel = pd.read_csv(res_dir / "panel_used.csv")
    table = pd.read_csv(res_dir / "results_table.csv")
    between = json.loads((res_dir / "between_within.json").read_text(encoding="utf-8"))
    flow = json.loads((res_dir / "sample_flow.json").read_text(encoding="utf-8"))
    bench = pd.read_json(resolve(cfg, cfg["benchmark"]["output"]), lines=True)
    _style()
    figs = resolve(cfg, "reports/figures")
    for name, fig in (("fig0_pipeline", fig_pipeline(flow)), ("fig1_wage_vs_exposure", fig_scatter(panel, None)),
                      ("fig2_coefficients", fig_forest(table, between)), ("fig3_bootstrap", fig_bootstrap(bench))):
        print("saved", _save(fig, figs, name))
    tables(panel, table, between, resolve(cfg, "reports/tables"))
    print("saved tables to reports/tables")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
