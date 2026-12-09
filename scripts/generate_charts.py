import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import gaussian_kde

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_CSV = os.path.join(BASE_DIR, "data", "results_final.csv")
SUMMARIES_DIR = os.path.join(BASE_DIR, "data", "summaries")
COMP_CSV = os.path.join(SUMMARIES_DIR, "phase2_comparison.csv")
SCEN_CSV = os.path.join(SUMMARIES_DIR, "phase2_per_scenario.csv")
EUC_CSV = os.path.join(SUMMARIES_DIR, "euclidean_distance.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "manuscript", "pics")
DPI = 300

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif", "Times"],
    "mathtext.fontset": "stix",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8,
    "figure.titlesize": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": DPI,
    "savefig.dpi": DPI,
})

STRATEGIES = ["A", "B", "C"]
STRATEGY_LABELS = {
    "A": "Strategy A\n(Raw)",
    "B": "Strategy B\n(Rule-Based)",
    "C": "Strategy C\n(Natural Lang.)",
}
STRATEGY_SHORT = {
    "A": "Strategy A (Raw)",
    "B": "Strategy B (Rule-Based)",
    "C": "Strategy C (Natural Language)",
}
STRATEGY_COLORS = {
    "A": "#0077BB",
    "B": "#009988",
    "C": "#CC3311",
}
STRATEGY_LINESTYLES = {
    "A": "-",
    "B": "--",
    "C": "-.",
}

SCENARIOS = ["normal", "warning", "critical"]
SCENARIO_CODE = {"normal": "Nm", "warning": "Wn", "critical": "Cr"}
SCENARIO_NAME = {"normal": "Normal", "warning": "Warning", "critical": "Critical"}
SCENARIO_COLORS = {
    "normal": "#0077BB",
    "warning": "#EE7733",
    "critical": "#CC3311",
}
SCENARIO_MARKERS = {
    "normal": "o",
    "warning": "^",
    "critical": "D",
}


def bounded_kde(values, grid, half_width=0.34):
    """Evaluate a boundary-reflected KDE on [0, 1] scaled to half_width."""
    vals = np.asarray(values, dtype=float)
    if len(vals) < 2 or np.allclose(vals.std(), 0.0):
        density = np.zeros_like(grid)
        idx = np.argmin(np.abs(grid - vals.mean()))
        density[idx] = 1.0
    else:
        reflected = np.concatenate([vals, -vals, 2.0 - vals])
        kde = gaussian_kde(reflected, bw_method="scott")
        density = kde(grid)
    max_d = density.max()
    if max_d > 0:
        density = (density / max_d) * half_width
    return density


def generate_faith_cu_distribution(df, comp_df):
    """Figure 2: Two-panel raincloud (half-violin + strip + median/IQR) per strategy."""
    print("Generating Figure 2: faith_cu_distribution.png ...")
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 4.0), sharey=True)
    rng = np.random.default_rng(42)
    grid = np.linspace(0.0, 1.0, 300)

    panels = [
        ("faithfulness", "(a) Faithfulness"),
        ("context_utilization", "(b) Context Utilization"),
    ]

    for ax, (metric, title) in zip(axes, panels):
        ax.axhline(0.0, color="#64748b", linestyle=":", linewidth=0.9, zorder=1)
        ax.grid(axis="y", linestyle=":", alpha=0.4, zorder=0)

        for idx, strat in enumerate(STRATEGIES):
            sub_vals = df[df["strategy"] == strat][metric].to_numpy()
            row = comp_df[(comp_df["Strategy_Code"] == strat) & (comp_df["Metric"] == metric)].iloc[0]
            med = float(row["Median"])
            q1 = float(row["Q1"])
            q3 = float(row["Q3"])
            fail_pct = float(row["Fail_Zero_Pct"])
            color = STRATEGY_COLORS[strat]

            # Half-violin on left of center idx
            density = bounded_kde(sub_vals, grid, half_width=0.33)
            ax.fill_betweenx(
                grid,
                idx - 0.04 - density,
                idx - 0.04,
                facecolor=color,
                alpha=0.32,
                edgecolor=color,
                linewidth=0.9,
                zorder=2,
            )

            # Strip / jitter points on right of center idx
            nonzero_mask = sub_vals > 0.0
            zero_mask = ~nonzero_mask
            if nonzero_mask.any():
                x_nz = idx + 0.07 + rng.uniform(0.0, 0.22, size=nonzero_mask.sum())
                ax.scatter(
                    x_nz,
                    sub_vals[nonzero_mask],
                    s=10,
                    color=color,
                    alpha=0.40,
                    edgecolors="none",
                    zorder=3,
                )
            if zero_mask.any():
                x_z = idx + 0.08 + rng.uniform(0.0, 0.22, size=zero_mask.sum())
                ax.scatter(
                    x_z,
                    np.zeros(zero_mask.sum()),
                    s=13,
                    color=color,
                    alpha=0.75,
                    edgecolors="#111111",
                    linewidths=0.4,
                    zorder=4,
                )

            # IQR bar and Median marker at center idx
            ax.plot([idx, idx], [q1, q3], color="#111111", linewidth=2.8, solid_capstyle="round", zorder=5)
            ax.scatter(
                [idx],
                [med],
                s=46,
                color="#ffffff",
                edgecolors="#111111",
                linewidths=1.4,
                marker="D",
                zorder=6,
            )

            # Direct dynamic annotation above [0, 1] range
            ax.text(
                idx,
                1.045,
                f"Med = {med:.3f}\n(Fail = {fail_pct:.1f}%)",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color=color,
                linespacing=1.15,
            )

        n_per_strat = int(comp_df["N"].iloc[0])
        ax.set_title(f"{title} (n = {n_per_strat}/strategy)", fontweight="bold", pad=8)
        ax.set_xticks(range(len(STRATEGIES)))
        ax.set_xticklabels([STRATEGY_LABELS[s] for s in STRATEGIES])
        ax.set_xlim(-0.48, 2.45)
        ax.set_ylim(-0.07, 1.24)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])

    axes[0].set_ylabel("RAGAS Score (0.0 to 1.0)")

    legend_handles = [
        Patch(facecolor="#64748b", alpha=0.32, edgecolor="#64748b", label="Density (bounded [0, 1])"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#64748b", alpha=0.55,
               markersize=4.5, label="Non-zero response"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#64748b", markeredgecolor="#111111",
               markeredgewidth=0.6, markersize=5, label="Zero score (== 0.0)"),
        Line2D([0], [0], color="#111111", lw=2.8, label="IQR (Q1–Q3)"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor="#ffffff", markeredgecolor="#111111",
               markeredgewidth=1.3, markersize=6, label="Median"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=5,
        frameon=False,
        bbox_to_anchor=(0.5, -0.01),
        columnspacing=1.1,
        handletextpad=0.4,
    )
    plt.tight_layout(rect=[0.0, 0.06, 1.0, 1.0])
    out_path = os.path.join(OUTPUT_DIR, "faith_cu_distribution.png")
    plt.savefig(out_path, dpi=DPI, bbox_inches="tight")
    plt.close()


def generate_scenario_comparison(df, scen_df):
    """Figure 3: Two-panel Violin + Median + 95% Bootstrap CI across scenarios per strategy."""
    print("Generating Figure 3: scenario_comparison.png ...")
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 4.1), sharey=True)
    grid = np.linspace(0.0, 1.0, 300)
    offsets = {"normal": -0.27, "warning": 0.0, "critical": 0.27}

    panels = [
        ("faithfulness", "(a) Faithfulness across Sensor Scenarios"),
        ("context_utilization", "(b) Context Utilization across Sensor Scenarios"),
    ]

    for ax, (metric, title) in zip(axes, panels):
        ax.axhline(0.0, color="#64748b", linestyle=":", linewidth=0.8, zorder=1)
        ax.grid(axis="y", linestyle=":", alpha=0.4, zorder=0)

        for idx, strat in enumerate(STRATEGIES):
            for scen in SCENARIOS:
                pos = idx + offsets[scen]
                sub_vals = df[(df["strategy"] == strat) & (df["scenario"] == scen)][metric].to_numpy()
                row = scen_df[
                    (scen_df["Strategy_Code"] == strat)
                    & (scen_df["Scenario"] == scen)
                    & (scen_df["Metric"] == metric)
                ].iloc[0]

                med = float(row["Median"])
                ci_lo = float(row["Median_CI_Low"])
                ci_hi = float(row["Median_CI_High"])
                color = SCENARIO_COLORS[scen]
                marker = SCENARIO_MARKERS[scen]

                # Symmetric violin bounded to [0, 1]
                density = bounded_kde(sub_vals, grid, half_width=0.115)
                ax.fill_betweenx(
                    grid,
                    pos - density,
                    pos + density,
                    facecolor=color,
                    alpha=0.30,
                    edgecolor=color,
                    linewidth=0.8,
                    zorder=2,
                )

                # 95% Bootstrap CI error bar and Median marker
                yerr_lo = max(0.0, med - ci_lo)
                yerr_hi = max(0.0, ci_hi - med)
                ax.errorbar(
                    [pos],
                    [med],
                    yerr=[[yerr_lo], [yerr_hi]],
                    fmt=marker,
                    color="#111111",
                    ecolor="#111111",
                    elinewidth=1.4,
                    capsize=2.8,
                    capthick=1.1,
                    markersize=5.2,
                    markerfacecolor=color,
                    markeredgecolor="#111111",
                    markeredgewidth=0.9,
                    zorder=5,
                )

                # Median label above [0, 1] range
                ax.text(
                    pos,
                    1.035,
                    f"{med:.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=7.3,
                    fontweight="bold",
                    color=color,
                )

        ax.set_title(title, fontweight="bold", pad=8)
        ax.set_xticks(range(len(STRATEGIES)))
        ax.set_xticklabels([STRATEGY_LABELS[s] for s in STRATEGIES])
        ax.set_xlim(-0.48, 2.48)
        ax.set_ylim(-0.05, 1.15)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])

    axes[0].set_ylabel("RAGAS Score (0.0 to 1.0)")

    # Build legend with dynamic sample counts from phase2_per_scenario.csv
    scen_counts = {
        scen: int(scen_df[scen_df["Scenario"] == scen]["N"].iloc[0])
        for scen in SCENARIOS
    }
    legend_handles = [
        Line2D(
            [0], [0],
            marker=SCENARIO_MARKERS[sc],
            color="#111111",
            lw=1.3,
            markerfacecolor=SCENARIO_COLORS[sc],
            markeredgecolor="#111111",
            markersize=5.5,
            label=f"{SCENARIO_NAME[sc]} ({SCENARIO_CODE[sc]}, n={scen_counts[sc]})",
        )
        for sc in SCENARIOS
    ] + [
        Patch(facecolor="#64748b", alpha=0.30, edgecolor="#64748b", label="Violin density + Median with 95% Bootstrap CI"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, -0.01),
        columnspacing=1.1,
        handletextpad=0.4,
    )
    plt.tight_layout(rect=[0.0, 0.06, 1.0, 1.0])
    out_path = os.path.join(OUTPUT_DIR, "scenario_comparison.png")
    plt.savefig(out_path, dpi=DPI, bbox_inches="tight")
    plt.close()


def generate_arrow_plot(scen_df, euc_df):
    """Figure 4: Trajectory plot (Faithfulness Median vs CU Median) with Nm/Wn/Cr labels & per-response d_i."""
    print("Generating Figure 4: arrow_plot.png ...")
    fig, ax = plt.subplots(figsize=(5.8, 4.9))

    ideal_x, ideal_y = 1.0, 1.0
    ax.scatter(
        ideal_x,
        ideal_y,
        marker="*",
        s=260,
        color="#FFD700",
        edgecolors="#111111",
        linewidths=1.0,
        zorder=20,
    )
    ax.text(
        0.955,
        0.995,
        "Ideal Point (1.0, 1.0)",
        ha="right",
        va="top",
        fontsize=8.0,
        fontweight="bold",
        color="#1e293b",
        bbox=dict(boxstyle="round,pad=0.25", fc="#fefce8", ec="#ca8a04", lw=0.9, alpha=0.95),
        zorder=21,
    )

    # Offsets (dx, dy, ha, va, use_leader) carefully placed to avoid all collisions
    label_offsets = {
        "A": {
            "normal":   (-0.025,  0.030, "right", "bottom", False),
            "warning":  (-0.030, -0.020, "right", "top",    False),
            "critical": ( 0.030,  0.020, "left",  "bottom", False),
        },
        "B": {
            "normal":   (-0.030,  0.028, "right", "bottom", False),
            "warning":  (-0.028, -0.025, "right", "top",    False),
            "critical": (-0.030,  0.012, "right", "bottom", False),
        },
        "C": {
            "normal":   ( 0.045,  0.085, "left",  "bottom", True),
            "warning":  ( 0.000, -0.068, "center","top",    True),
            "critical": (-0.065,  0.080, "right", "bottom", True),
        },
    }

    for strat in STRATEGIES:
        color = STRATEGY_COLORS[strat]
        pts = {}
        for scen in SCENARIOS:
            f_med = float(
                scen_df[
                    (scen_df["Strategy_Code"] == strat)
                    & (scen_df["Scenario"] == scen)
                    & (scen_df["Metric"] == "faithfulness")
                ]["Median"].iloc[0]
            )
            cu_med = float(
                scen_df[
                    (scen_df["Strategy_Code"] == strat)
                    & (scen_df["Scenario"] == scen)
                    & (scen_df["Metric"] == "context_utilization")
                ]["Median"].iloc[0]
            )
            pts[scen] = (f_med, cu_med)

        z_base = 10 if strat == "C" else 6
        for scen in SCENARIOS:
            x_val, y_val = pts[scen]
            m_size = 62 if scen != "critical" else 56
            ax.scatter(
                x_val,
                y_val,
                marker=SCENARIO_MARKERS[scen],
                s=m_size,
                color=color,
                edgecolors="#111111",
                linewidths=0.8,
                zorder=z_base,
            )

        # Trajectory arrows Nm -> Wn -> Cr
        for sc_from, sc_to in [("normal", "warning"), ("warning", "critical")]:
            x0, y0 = pts[sc_from]
            x1, y1 = pts[sc_to]
            if np.hypot(x1 - x0, y1 - y0) > 1e-4:
                ax.annotate(
                    "",
                    xy=(x1, y1),
                    xytext=(x0, y0),
                    arrowprops=dict(
                        arrowstyle="->",
                        color=color,
                        lw=1.7,
                        shrinkA=5,
                        shrinkB=5,
                        mutation_scale=12,
                    ),
                    zorder=z_base - 1,
                )

        # Subtle dashed guide lines from Nm and Cr to Ideal Point
        ax.plot(
            [pts["normal"][0], ideal_x],
            [pts["normal"][1], ideal_y],
            linestyle="--",
            color=color,
            alpha=0.25,
            lw=0.9,
            zorder=2,
        )
        ax.plot(
            [pts["critical"][0], ideal_x],
            [pts["critical"][1], ideal_y],
            linestyle=":",
            color=color,
            alpha=0.35,
            lw=1.0,
            zorder=2,
        )

        # Scenario labels Nm, Wn, Cr
        for scen in SCENARIOS:
            px, py = pts[scen]
            dx, dy, ha, va, use_leader = label_offsets[strat][scen]
            lbl = SCENARIO_CODE[scen]
            if use_leader:
                ax.annotate(
                    lbl,
                    xy=(px, py),
                    xytext=(px + dx, py + dy),
                    ha=ha,
                    va=va,
                    fontsize=8.2,
                    fontweight="bold",
                    color=color,
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.75, shrinkA=0, shrinkB=3),
                    zorder=15,
                )
            else:
                ax.text(
                    px + dx,
                    py + dy,
                    lbl,
                    ha=ha,
                    va=va,
                    fontsize=8.2,
                    fontweight="bold",
                    color=color,
                    zorder=15,
                )

    # Dynamic per-response Euclidean distance box from euclidean_distance.csv
    dist_lines = ["Per-Response $d_i$ — Med [IQR]:"]
    for strat in STRATEGIES:
        parts = []
        for scen in SCENARIOS:
            r = euc_df[(euc_df["Scope"] == scen) & (euc_df["Strategy_Code"] == strat)].iloc[0]
            parts.append(f"{SCENARIO_CODE[scen]} {r['Median']:.3f} [{r['IQR']:.2f}]")
        r_all = euc_df[(euc_df["Scope"] == "overall") & (euc_df["Strategy_Code"] == strat)].iloc[0]
        dist_lines.append(
            f"Strat {strat}: " + ", ".join(parts) + f" (All: {r_all['Median']:.3f})"
        )

    ax.text(
        0.985,
        0.13,
        "\n".join(dist_lines),
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=6.7,
        color="#1e293b",
        linespacing=1.28,
        bbox=dict(boxstyle="round,pad=0.35", fc="#ffffff", ec="#cbd5e1", lw=0.9, alpha=0.96),
        zorder=20,
    )

    legend_elements = [
        Line2D([0], [0], color=STRATEGY_COLORS[s], lw=2.0, label=STRATEGY_SHORT[s])
        for s in STRATEGIES
    ] + [
        Line2D(
            [0], [0],
            marker=SCENARIO_MARKERS[sc],
            color="none",
            markerfacecolor="#64748b",
            markeredgecolor="#111111",
            markersize=5.5,
            label=f"{SCENARIO_NAME[sc]} ({SCENARIO_CODE[sc]})",
        )
        for sc in SCENARIOS
    ]
    ax.legend(
        handles=legend_elements,
        loc="center right",
        bbox_to_anchor=(0.985, 0.57),
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cbd5e1",
        framealpha=0.94,
        fontsize=7.4,
        handlelength=1.6,
    )

    ax.set_xlabel("Faithfulness (Median)")
    ax.set_ylabel("Context Utilization (Median)")
    ax.set_title("Strategy Trajectory Across Sensor Stress Scenarios", fontweight="bold", pad=8)
    ax.set_xlim(-0.04, 1.07)
    ax.set_ylim(-0.12, 1.07)
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(linestyle=":", alpha=0.35)

    plt.tight_layout()
    out_path = os.path.join(OUTPUT_DIR, "arrow_plot.png")
    plt.savefig(out_path, dpi=DPI, bbox_inches="tight")
    plt.close()


def generate_ecdf_sensitivity(df, comp_df):
    """Figure 5: Two-panel ECDF with threshold lines at 0.0, 0.1, 0.2, 0.3."""
    print("Generating Figure 5: ecdf_sensitivity.png ...")
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.9), sharey=True)
    thresholds = [0.0, 0.1, 0.2, 0.3]

    panels = [
        ("faithfulness", "(a) Faithfulness ECDF", "Fail_Zero_Pct", "Fail_Le03_Pct"),
        ("context_utilization", "(b) Context Utilization ECDF", "Fail_Zero_Pct", "Fail_Le03_Pct"),
    ]

    for ax, (metric, title, col_t0, col_t3) in zip(axes, panels):
        ax.fill_between([0.0, 0.3], 0.0, 100.0, color="#f1f5f9", alpha=0.85, zorder=0)
        ax.grid(axis="y", linestyle=":", alpha=0.4, zorder=0)

        for t in thresholds:
            ax.plot([t, t], [0.0, 100.0], color="#475569", linestyle="--", linewidth=0.85, alpha=0.75, zorder=2)
            ax.text(
                t,
                102.0,
                f"{t:.1f}",
                ha="center",
                va="bottom",
                fontsize=7.3,
                color="#334155",
                fontweight="bold",
            )

        for strat in STRATEGIES:
            vals = np.sort(df[df["strategy"] == strat][metric].to_numpy())
            n = len(vals)
            # Collapse ties so the vertical step at repeated values (especially 0.0) renders cleanly
            uniq_x, counts = np.unique(vals, return_counts=True)
            cum_pct = np.cumsum(counts) / n * 100.0

            xs = np.concatenate([[-0.03], uniq_x, [1.0]])
            ys = np.concatenate([[0.0], cum_pct, [100.0]])
            color = STRATEGY_COLORS[strat]

            ax.step(
                xs,
                ys,
                where="post",
                color=color,
                linestyle=STRATEGY_LINESTYLES[strat],
                linewidth=1.9,
                label=STRATEGY_SHORT[strat],
                zorder=4,
            )

            # Mark exact values at threshold cutoffs 0.0, 0.1, 0.2, 0.3
            for t in thresholds:
                pct_at_t = (vals <= t).mean() * 100.0
                ax.scatter([t], [pct_at_t], s=18, color=color, edgecolors="#ffffff", linewidths=0.5, zorder=6)

        # Callout box summarizing failure rate from tau=0.0 to tau=0.3 dynamically
        summary_lines = [r"Failure Rate ($\tau = 0.0 \rightarrow 0.3$):"]
        for strat in STRATEGIES:
            row = comp_df[(comp_df["Strategy_Code"] == strat) & (comp_df["Metric"] == metric)].iloc[0]
            p0 = float(row[col_t0])
            p3 = float(row[col_t3])
            summary_lines.append(f"Strat {strat}: {p0:.1f}% \u2192 {p3:.1f}%")

        box_y = 0.04 if metric == "faithfulness" else 0.04
        ax.text(
            0.97,
            box_y,
            "\n".join(summary_lines),
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=7.2,
            color="#1e293b",
            linespacing=1.25,
            bbox=dict(boxstyle="round,pad=0.32", fc="#ffffff", ec="#cbd5e1", lw=0.9, alpha=0.94),
            zorder=8,
        )

        ax.set_title(title, fontweight="bold", pad=15)
        ax.set_xlabel("RAGAS Score Threshold ($\\tau$)")
        ax.set_xlim(-0.04, 1.03)
        ax.set_ylim(-2.0, 108.0)
        ax.set_xticks([0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0])
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0f}%"))

    axes[0].set_ylabel("Cumulative Responses ≤ $\\tau$ (%)")

    legend_handles = [
        Line2D([0], [0], color=STRATEGY_COLORS[s], linestyle=STRATEGY_LINESTYLES[s], lw=2.0, label=STRATEGY_SHORT[s])
        for s in STRATEGIES
    ] + [
        Line2D([0], [0], color="#475569", linestyle="--", lw=1.0, label=r"Sensitivity thresholds ($\tau \in \{0.0, 0.1, 0.2, 0.3\}$)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, -0.01),
        columnspacing=1.1,
        handletextpad=0.5,
    )
    plt.tight_layout(rect=[0.0, 0.06, 1.0, 1.0])
    out_path = os.path.join(OUTPUT_DIR, "ecdf_sensitivity.png")
    plt.savefig(out_path, dpi=DPI, bbox_inches="tight")
    plt.close()


def remove_obsolete_figures():
    """Remove obsolete redundant charts replaced by ECDF and scenario violin plots."""
    for obsolete in ["failure_rate.png", "dual_heatmap_scenario.png"]:
        path = os.path.join(OUTPUT_DIR, obsolete)
        if os.path.exists(path):
            os.remove(path)
            print(f"Removed obsolete figure: {path}")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for req_path in [INPUT_CSV, COMP_CSV, SCEN_CSV, EUC_CSV]:
        if not os.path.exists(req_path):
            raise FileNotFoundError(f"Required data file not found: {req_path}")

    df = pd.read_csv(INPUT_CSV)
    comp_df = pd.read_csv(COMP_CSV)
    scen_df = pd.read_csv(SCEN_CSV)
    euc_df = pd.read_csv(EUC_CSV)

    generate_faith_cu_distribution(df, comp_df)
    generate_scenario_comparison(df, scen_df)
    generate_arrow_plot(scen_df, euc_df)
    generate_ecdf_sensitivity(df, comp_df)
    remove_obsolete_figures()
    print("All 4 revised figures generated cleanly in:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
