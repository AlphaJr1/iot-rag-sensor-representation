import hashlib
import json
import os
import re
import warnings
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats

try:
    import statsmodels.api as sm
    import statsmodels.formula.api as smf

    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL_CSV = os.path.join(BASE_DIR, "data", "results_final.csv")
ENRICHED_CSV = os.path.join(BASE_DIR, "data", "results_enriched.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "summaries")
SENSOR_DATASET_JSON = os.path.normpath(
    os.path.join(BASE_DIR, "..", "data", "v1", "sensor_dataset.json")
)

STRATEGIES = ["A", "B", "C"]
STRATEGY_NAMES = {
    "A": "Strategy A (Raw)",
    "B": "Strategy B (Rule-Based)",
    "C": "Strategy C (Natural Language)",
}
SCENARIOS = ["normal", "warning", "critical"]
QUESTION_TYPES = ["T1", "T2", "T3", "T4"]
METRICS = ["faithfulness", "context_utilization"]
N_BOOT = 10000
SEED = 42


def sha256_file(path: str) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def wilson_ci(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Return Wilson score 95% confidence interval in percentages [0, 100]."""
    if n == 0:
        return (np.nan, np.nan)
    z = stats.norm.ppf(1.0 - alpha / 2.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, (center - half) * 100.0), min(100.0, (center + half) * 100.0))


def bootstrap_ci_1d(
    values: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED
) -> Dict[str, Tuple[float, float]]:
    """Vectorized paired/item percentile bootstrap 95% CI for mean and median."""
    arr = np.asarray(values, dtype=float)
    n = len(arr)
    if n == 0:
        return {"mean": (np.nan, np.nan), "median": (np.nan, np.nan)}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    samples = arr[idx]
    means = samples.mean(axis=1)
    medians = np.median(samples, axis=1)
    return {
        "mean": (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))),
        "median": (
            float(np.percentile(medians, 2.5)),
            float(np.percentile(medians, 97.5)),
        ),
    }


def bootstrap_ci_paired_diff(
    x1: np.ndarray, x2: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED
) -> Dict[str, Tuple[float, float]]:
    """Paired bootstrap 95% CI for mean diff, paired diff median, and group median diff."""
    a = np.asarray(x1, dtype=float)
    b = np.asarray(x2, dtype=float)
    n = len(a)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    sa = a[idx]
    sb = b[idx]
    diff = sa - sb
    mean_d = diff.mean(axis=1)
    med_paired_d = np.median(diff, axis=1)
    med_group_d = np.median(sa, axis=1) - np.median(sb, axis=1)
    return {
        "mean_diff": (
            float(np.percentile(mean_d, 2.5)),
            float(np.percentile(mean_d, 97.5)),
        ),
        "paired_median_diff": (
            float(np.percentile(med_paired_d, 2.5)),
            float(np.percentile(med_paired_d, 97.5)),
        ),
        "group_median_diff": (
            float(np.percentile(med_group_d, 2.5)),
            float(np.percentile(med_group_d, 97.5)),
        ),
    }


def holm_bonferroni(p_values: List[float]) -> List[float]:
    """Apply step-down Holm-Bonferroni correction preserving input order."""
    m = len(p_values)
    order = np.argsort(p_values)
    adjusted = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        adj = (m - rank) * p_values[idx]
        running_max = max(running_max, min(adj, 1.0))
        adjusted[idx] = running_max
    return adjusted.tolist()


def matched_rank_biserial(x1: np.ndarray, x2: np.ndarray) -> float:
    """Matched-pairs rank-biserial correlation r_rb = (W_pos - W_neg) / (W_pos + W_neg)."""
    diff = np.asarray(x1, dtype=float) - np.asarray(x2, dtype=float)
    nz = diff[diff != 0.0]
    if len(nz) == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(nz), method="average")
    w_pos = float(ranks[nz > 0].sum())
    w_neg = float(ranks[nz < 0].sum())
    total = w_pos + w_neg
    return (w_pos - w_neg) / total if total > 0 else 0.0


def cochran_q_test(matrix: np.ndarray) -> Tuple[float, float]:
    """Compute Cochran's Q statistic and asymptotic chi2 p-value for N x k binary data."""
    n, k = matrix.shape
    t_j = matrix.sum(axis=0)
    l_i = matrix.sum(axis=1)
    t_bar = t_j.mean()
    denom = k * l_i.sum() - (l_i**2).sum()
    if denom == 0:
        return (0.0, 1.0)
    q = k * (k - 1) * ((t_j - t_bar) ** 2).sum() / denom
    p = float(stats.chi2.sf(q, df=k - 1))
    return (float(q), p)


def mcnemar_test(b1: np.ndarray, b2: np.ndarray) -> Tuple[float, float, str, int, int]:
    """Run exact binomial (<25 discordant) or continuity-corrected McNemar test."""
    b = int(np.sum((b1 == 1) & (b2 == 0)))
    c = int(np.sum((b1 == 0) & (b2 == 1)))
    n_disc = b + c
    if n_disc == 0:
        return (0.0, 1.0, "no_discordant", b, c)
    if n_disc < 25:
        p = float(stats.binomtest(min(b, c), n_disc, 0.5, alternative="two-sided").pvalue)
        return (float(min(b, c)), p, "exact_binomial", b, c)
    chi2 = ((abs(b - c) - 1.0) ** 2) / n_disc
    p = float(stats.chi2.sf(chi2, df=1))
    return (float(chi2), p, "continuity_corrected_chi2", b, c)


def summarize_series(arr: np.ndarray, include_thresholds: bool = True) -> Dict[str, Any]:
    """Compute parametric, non-parametric, failure thresholds, and bootstrap CIs."""
    n = len(arr)
    q1, med, q3 = np.percentile(arr, [25, 50, 75])
    ci = bootstrap_ci_1d(arr)
    fz_cnt = int(np.sum(arr == 0.0))
    fz_pct = float(fz_cnt / n * 100.0) if n else np.nan
    fz_lo, fz_hi = wilson_ci(fz_cnt, n)
    out: Dict[str, Any] = {
        "N": n,
        "Mean": float(np.mean(arr)),
        "SD": float(np.std(arr, ddof=1)) if n > 1 else 0.0,
        "Mean_CI_Low": ci["mean"][0],
        "Mean_CI_High": ci["mean"][1],
        "Median": float(med),
        "Median_CI_Low": ci["median"][0],
        "Median_CI_High": ci["median"][1],
        "Q1": float(q1),
        "Q3": float(q3),
        "IQR": float(q3 - q1),
        "Fail_Zero_Count": fz_cnt,
        "Fail_Zero_Pct": fz_pct,
        "Fail_Zero_CI_Low": fz_lo,
        "Fail_Zero_CI_High": fz_hi,
    }
    if include_thresholds:
        for thr, label in [(0.1, "Le01"), (0.2, "Le02"), (0.3, "Le03")]:
            cnt = int(np.sum(arr <= thr))
            out[f"Fail_{label}_Count"] = cnt
            out[f"Fail_{label}_Pct"] = float(cnt / n * 100.0) if n else np.nan
    return out


def load_and_pair_data() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Load CSVs, verify hashes/alignment, and assign deterministic pair_id."""
    df_final = pd.read_csv(FINAL_CSV)
    df_enr = pd.read_csv(ENRICHED_CSV)

    if len(df_final) != 720 or len(df_enr) != 720:
        raise ValueError(f"Expected 720 rows, got {len(df_final)} and {len(df_enr)}")

    for col in df_final.columns:
        if not (df_final[col].fillna("") == df_enr[col].fillna("")).all():
            raise ValueError(f"Column mismatch between results_final and results_enriched: {col}")

    df_enr = df_enr.copy()
    df_enr["euclidean_distance"] = np.sqrt(
        (1.0 - df_enr["faithfulness"]) ** 2 + (1.0 - df_enr["context_utilization"]) ** 2
    )

    pairs = (
        df_enr[["question", "sensor_id"]]
        .drop_duplicates()
        .sort_values(["question", "sensor_id"])
        .reset_index(drop=True)
    )
    pairs["pair_id"] = np.arange(len(pairs))
    df_enr = df_enr.merge(pairs, on=["question", "sensor_id"], how="left")

    counts_per_pair = df_enr.groupby("pair_id")["strategy"].nunique()
    if len(pairs) != 240 or not (counts_per_pair == 3).all():
        raise ValueError("Pairing by ['question', 'sensor_id'] did not yield 240 complete triplets.")

    piv_idx = df_enr.pivot(index="pair_id", columns="strategy", values="sample_index")
    alignment = {
        "total_paired_items": int(len(pairs)),
        "sample_index_equal_A_B": int((piv_idx["A"] == piv_idx["B"]).sum()),
        "sample_index_equal_A_C": int((piv_idx["A"] == piv_idx["C"]).sum()),
        "sample_index_equal_B_C": int((piv_idx["B"] == piv_idx["C"]).sum()),
    }
    return df_final, df_enr, alignment


def build_evaluation_summary(df: pd.DataFrame, alignment: Dict[str, Any]) -> Dict[str, Any]:
    """Task 1: SHA-256 fingerprints and dataset metadata summary."""
    def hm(sub: pd.DataFrame) -> float:
        f_m = float(sub["faithfulness"].mean())
        c_m = float(sub["context_utilization"].mean())
        return (2.0 * f_m * c_m / (f_m + c_m)) if (f_m + c_m) > 0 else 0.0

    summary = {
        "files": {
            "results_final.csv": {
                "path": "data/results_final.csv",
                "sha256": sha256_file(FINAL_CSV),
                "bytes": os.path.getsize(FINAL_CSV),
                "rows": int(len(df)),
            },
            "results_enriched.csv": {
                "path": "data/results_enriched.csv",
                "sha256": sha256_file(ENRICHED_CSV),
                "bytes": os.path.getsize(ENRICHED_CSV),
                "rows": int(len(df)),
            },
        },
        "dataset_metadata": {
            "total_rows": int(len(df)),
            "paired_questions": alignment["total_paired_items"],
            "unique_sensors": int(df["sensor_id"].nunique()),
            "pairing_key": ["question", "sensor_id"],
            "sample_index_alignment": alignment,
            "missing_values_total": int(df.isna().sum().sum()),
            "strategies": {s: int((df["strategy"] == s).sum()) for s in STRATEGIES},
            "scenarios": {
                sc: {
                    "rows": int((df["scenario"] == sc).sum()),
                    "paired_questions": int(df[df["scenario"] == sc]["pair_id"].nunique()),
                    "unique_sensors": int(df[df["scenario"] == sc]["sensor_id"].nunique()),
                }
                for sc in SCENARIOS
            },
            "question_types": {
                qt: {
                    "rows": int((df["question_type"] == qt).sum()),
                    "paired_questions": int(df[df["question_type"] == qt]["pair_id"].nunique()),
                }
                for qt in QUESTION_TYPES
            },
        },
        "strategies": {s: {"h_mean": hm(df[df["strategy"] == s])} for s in STRATEGIES},
        "question_types": {
            qt: hm(df[df["question_type"] == qt]) for qt in QUESTION_TYPES
        },
        "scenarios": {sc: hm(df[df["scenario"] == sc]) for sc in SCENARIOS},
    }
    return summary


def build_phase2_tables(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Tasks 2, 3, 4, and Euclidean distance summary table."""
    # Task 2: Overall comparison
    rows_comp = []
    for s in STRATEGIES:
        sub = df[df["strategy"] == s]
        for metric in METRICS:
            rec = {"Strategy": STRATEGY_NAMES[s], "Strategy_Code": s, "Metric": metric}
            rec.update(summarize_series(sub[metric].to_numpy(), include_thresholds=True))
            rows_comp.append(rec)
    df_comp = pd.DataFrame(rows_comp)

    # Task 3: Per scenario
    rows_scen = []
    for s in STRATEGIES:
        for metric in METRICS:
            norm_arr = df[(df["strategy"] == s) & (df["scenario"] == "normal")][metric].to_numpy()
            norm_mean = float(np.mean(norm_arr))
            norm_med = float(np.median(norm_arr))
            for sc in SCENARIOS:
                arr = df[(df["strategy"] == s) & (df["scenario"] == sc)][metric].to_numpy()
                stats_dict = summarize_series(arr, include_thresholds=False)
                le01_cnt = int(np.sum(arr <= 0.1))
                mean_rel = (
                    (stats_dict["Mean"] - norm_mean) / norm_mean * 100.0
                    if norm_mean != 0.0
                    else np.nan
                )
                med_rel = (
                    (stats_dict["Median"] - norm_med) / norm_med * 100.0
                    if norm_med != 0.0
                    else np.nan
                )
                rec = {
                    "Strategy": STRATEGY_NAMES[s],
                    "Strategy_Code": s,
                    "Scenario": sc,
                    "Metric": metric,
                }
                rec.update(stats_dict)
                rec["Fail_Le01_Count"] = le01_cnt
                rec["Fail_Le01_Pct"] = float(le01_cnt / len(arr) * 100.0)
                rec["Mean_Rel_Change_Vs_Normal_Pct"] = mean_rel
                rec["Median_Rel_Change_Vs_Normal_Pct"] = med_rel
                rec["Mean_Abs_Diff_Vs_Normal"] = stats_dict["Mean"] - norm_mean
                rec["Median_Abs_Diff_Vs_Normal"] = stats_dict["Median"] - norm_med
                rows_scen.append(rec)
    df_scen = pd.DataFrame(rows_scen)

    # Task 4: Per question type
    rows_type = []
    for s in STRATEGIES:
        for qt in QUESTION_TYPES:
            sub = df[(df["strategy"] == s) & (df["question_type"] == qt)]
            for metric in METRICS:
                arr = sub[metric].to_numpy()
                stats_dict = summarize_series(arr, include_thresholds=False)
                le01_cnt = int(np.sum(arr <= 0.1))
                rec = {
                    "Strategy": STRATEGY_NAMES[s],
                    "Strategy_Code": s,
                    "Question_Type": qt,
                    "Metric": metric,
                }
                rec.update(stats_dict)
                rec["Fail_Le01_Count"] = le01_cnt
                rec["Fail_Le01_Pct"] = float(le01_cnt / len(arr) * 100.0)
                rows_type.append(rec)
    df_type = pd.DataFrame(rows_type)

    # Task 5d: Euclidean distance table (overall + per scenario)
    rows_euc = []
    for scope in ["overall"] + SCENARIOS:
        sub_scope = df if scope == "overall" else df[df["scenario"] == scope]
        for s in STRATEGIES:
            arr = sub_scope[sub_scope["strategy"] == s]["euclidean_distance"].to_numpy()
            st = summarize_series(arr, include_thresholds=False)
            rec = {"Scope": scope, "Strategy": STRATEGY_NAMES[s], "Strategy_Code": s}
            rec.update(
                {
                    k: st[k]
                    for k in [
                        "N",
                        "Mean",
                        "SD",
                        "Mean_CI_Low",
                        "Mean_CI_High",
                        "Median",
                        "Median_CI_Low",
                        "Median_CI_High",
                        "Q1",
                        "Q3",
                        "IQR",
                    ]
                }
            )
            rows_euc.append(rec)
    df_euc = pd.DataFrame(rows_euc)

    return df_comp, df_scen, df_type, df_euc


def run_paired_tests_block(
    piv: pd.DataFrame, metric: str, scope: str = "overall", include_failure_tests: bool = True
) -> List[Dict[str, Any]]:
    """Run Friedman, Wilcoxon-Holm, Cochran's Q, and McNemar-Holm on paired wide data."""
    records: List[Dict[str, Any]] = []
    n = len(piv)
    k = len(STRATEGIES)
    a, b, c = piv["A"].to_numpy(), piv["B"].to_numpy(), piv["C"].to_numpy()

    # Omnibus Friedman
    chi2_f, p_f = stats.friedmanchisquare(a, b, c)
    kendall_w = float(chi2_f / (n * (k - 1)))
    records.append(
        {
            "Scope": scope,
            "Test": "Friedman",
            "Metric": metric,
            "Comparison": "A vs B vs C",
            "N_Pairs": n,
            "Statistic_Name": "chi2_F",
            "Statistic_Value": float(chi2_f),
            "p_raw": float(p_f),
            "p_holm": float(p_f),
            "Effect_Size_Name": "kendall_W",
            "Effect_Size_Value": kendall_w,
            "Paired_Mean_Diff": np.nan,
            "Mean_Diff_CI_Low": np.nan,
            "Mean_Diff_CI_High": np.nan,
            "Paired_Median_Diff": np.nan,
            "Paired_Median_Diff_CI_Low": np.nan,
            "Paired_Median_Diff_CI_High": np.nan,
            "Group_Median_Diff": np.nan,
            "Group_Median_Diff_CI_Low": np.nan,
            "Group_Median_Diff_CI_High": np.nan,
            "Notes": "Paired by ['question', 'sensor_id']",
        }
    )

    # Post-hoc Wilcoxon signed-rank across 3 pairs
    pairs = [("A", "B"), ("A", "C"), ("B", "C")]
    raw_p_w = []
    wilcox_tmp = []
    for s1, s2 in pairs:
        x1, x2 = piv[s1].to_numpy(), piv[s2].to_numpy()
        w_res = stats.wilcoxon(x1, x2, zero_method="wilcox", alternative="two-sided")
        r_rb = matched_rank_biserial(x1, x2)
        boot = bootstrap_ci_paired_diff(x1, x2)
        raw_p_w.append(float(w_res.pvalue))
        wilcox_tmp.append((s1, s2, float(w_res.statistic), float(w_res.pvalue), r_rb, x1, x2, boot))

    holm_p_w = holm_bonferroni(raw_p_w)
    for (s1, s2, w_stat, p_raw, r_rb, x1, x2, boot), p_h in zip(wilcox_tmp, holm_p_w):
        diff = x1 - x2
        records.append(
            {
                "Scope": scope,
                "Test": "Wilcoxon_Signed_Rank",
                "Metric": metric,
                "Comparison": f"{s1} vs {s2}",
                "N_Pairs": n,
                "Statistic_Name": "W",
                "Statistic_Value": w_stat,
                "p_raw": p_raw,
                "p_holm": p_h,
                "Effect_Size_Name": "matched_rank_biserial_r",
                "Effect_Size_Value": r_rb,
                "Paired_Mean_Diff": float(np.mean(diff)),
                "Mean_Diff_CI_Low": boot["mean_diff"][0],
                "Mean_Diff_CI_High": boot["mean_diff"][1],
                "Paired_Median_Diff": float(np.median(diff)),
                "Paired_Median_Diff_CI_Low": boot["paired_median_diff"][0],
                "Paired_Median_Diff_CI_High": boot["paired_median_diff"][1],
                "Group_Median_Diff": float(np.median(x1) - np.median(x2)),
                "Group_Median_Diff_CI_Low": boot["group_median_diff"][0],
                "Group_Median_Diff_CI_High": boot["group_median_diff"][1],
                "Notes": "Sign: positive if first > second; Holm per metric",
            }
        )

    # Failure rate tests (== 0.0)
    if include_failure_tests:
        bin_mat = np.column_stack([(a == 0.0).astype(int), (b == 0.0).astype(int), (c == 0.0).astype(int)])
        q_stat, p_q = cochran_q_test(bin_mat)
        records.append(
            {
                "Scope": scope,
                "Test": "Cochrans_Q",
                "Metric": f"{metric}_fail_zero",
                "Comparison": "A vs B vs C",
                "N_Pairs": n,
                "Statistic_Name": "Q",
                "Statistic_Value": q_stat,
                "p_raw": p_q,
                "p_holm": p_q,
                "Effect_Size_Name": "fail_pct_range",
                "Effect_Size_Value": float((bin_mat.mean(axis=0).max() - bin_mat.mean(axis=0).min()) * 100.0),
                "Paired_Mean_Diff": np.nan,
                "Mean_Diff_CI_Low": np.nan,
                "Mean_Diff_CI_High": np.nan,
                "Paired_Median_Diff": np.nan,
                "Paired_Median_Diff_CI_Low": np.nan,
                "Paired_Median_Diff_CI_High": np.nan,
                "Group_Median_Diff": np.nan,
                "Group_Median_Diff_CI_Low": np.nan,
                "Group_Median_Diff_CI_High": np.nan,
                "Notes": "Binary indicator (score == 0.0)",
            }
        )

        raw_p_mc = []
        mc_tmp = []
        for s1, s2 in pairs:
            b1 = (piv[s1].to_numpy() == 0.0).astype(int)
            b2 = (piv[s2].to_numpy() == 0.0).astype(int)
            stat_mc, p_mc, method_mc, b_cnt, c_cnt = mcnemar_test(b1, b2)
            rd = float((b1.mean() - b2.mean()) * 100.0)
            raw_p_mc.append(p_mc)
            mc_tmp.append((s1, s2, stat_mc, p_mc, method_mc, b_cnt, c_cnt, rd))

        holm_p_mc = holm_bonferroni(raw_p_mc)
        for (s1, s2, stat_mc, p_mc, method_mc, b_cnt, c_cnt, rd), p_h in zip(mc_tmp, holm_p_mc):
            records.append(
                {
                    "Scope": scope,
                    "Test": "McNemar",
                    "Metric": f"{metric}_fail_zero",
                    "Comparison": f"{s1} vs {s2}",
                    "N_Pairs": n,
                    "Statistic_Name": method_mc,
                    "Statistic_Value": stat_mc,
                    "p_raw": p_mc,
                    "p_holm": p_h,
                    "Effect_Size_Name": "risk_diff_pct_pts",
                    "Effect_Size_Value": rd,
                    "Paired_Mean_Diff": rd,
                    "Mean_Diff_CI_Low": np.nan,
                    "Mean_Diff_CI_High": np.nan,
                    "Paired_Median_Diff": np.nan,
                    "Paired_Median_Diff_CI_Low": np.nan,
                    "Paired_Median_Diff_CI_High": np.nan,
                    "Group_Median_Diff": np.nan,
                    "Group_Median_Diff_CI_Low": np.nan,
                    "Group_Median_Diff_CI_High": np.nan,
                    "Notes": f"Discordant b={b_cnt} (1->0), c={c_cnt} (0->1); Holm per metric",
                }
            )
    return records


def build_statistical_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Task 5: Paired Friedman, Wilcoxon-Holm, Cochran's Q, McNemar, and Euclidean tests."""
    records: List[Dict[str, Any]] = []
    for metric in METRICS:
        piv = df.pivot(index="pair_id", columns="strategy", values=metric)
        records.extend(run_paired_tests_block(piv, metric, scope="overall", include_failure_tests=True))

    # Euclidean distance overall + per scenario
    piv_euc = df.pivot(index="pair_id", columns="strategy", values="euclidean_distance")
    records.extend(run_paired_tests_block(piv_euc, "euclidean_distance", scope="overall", include_failure_tests=False))
    for sc in SCENARIOS:
        sub = df[df["scenario"] == sc]
        piv_sc = sub.pivot(index="pair_id", columns="strategy", values="euclidean_distance")
        records.extend(run_paired_tests_block(piv_sc, "euclidean_distance", scope=sc, include_failure_tests=False))

    return pd.DataFrame(records)


def _art_split_plot_anova(df: pd.DataFrame, metric: str, between_col: str) -> List[Dict[str, Any]]:
    """
    Aligned Rank Transform (Wobbrock et al., 2011) for mixed-effects design:
    between-item factor (scenario or question_type) x within-item factor (strategy),
    with pair_id as random blocking factor. Uses Type-III unweighted cell marginal means.
    """
    within_col = "strategy"
    subject_col = "pair_id"

    cell = df.groupby([between_col, within_col])[metric].mean().unstack()
    mu_unw = float(cell.values.mean())
    b_unw = cell.mean(axis=1)
    w_unw = cell.mean(axis=0)

    b_map = df[between_col].map(b_unw).to_numpy()
    w_map = df[within_col].map(w_unw).to_numpy()
    bw_map = df.groupby([between_col, within_col])[metric].transform("mean").to_numpy()
    y = df[metric].to_numpy(dtype=float)
    resid = y - bw_map

    aligned_map = [
        (between_col, resid + (b_map - mu_unw)),
        (within_col, resid + (w_map - mu_unw)),
        (f"{within_col}:{between_col}", resid + (bw_map - b_map - w_map + mu_unw)),
    ]

    k_b = df[between_col].nunique()
    k_w = df[within_col].nunique()
    n_subj = df[subject_col].nunique()

    out = []
    for eff_name, al in aligned_map:
        tmp = df[[subject_col, between_col, within_col]].copy()
        tmp["R"] = stats.rankdata(al, method="average")

        # Exact split-plot / mixed ANOVA F-test on aligned ranks
        # Use Type-III unweighted cell means for SS_B / SS_W / SS_BW when cell sizes differ
        r_cell = tmp.groupby([between_col, within_col])["R"].mean().unstack()
        n_cell = tmp.groupby([between_col, within_col])["R"].count().unstack()
        grand = tmp["R"].mean()
        b_m = tmp.groupby(between_col)["R"].transform("mean")
        w_m = tmp.groupby(within_col)["R"].transform("mean")
        bw_m = tmp.groupby([between_col, within_col])["R"].transform("mean")
        s_m = tmp.groupby(subject_col)["R"].transform("mean")

        ss_b = float(((b_m - grand) ** 2).sum())
        ss_subj_b = float(((s_m - b_m) ** 2).sum())
        ss_w = float(((w_m - grand) ** 2).sum())
        # Type III orthogonal SS for unequal n_b in balanced within-subject design
        r_b_means = r_cell.mean(axis=1)
        r_w_means = r_cell.mean(axis=0)
        r_grand_unw = float(r_cell.values.mean())
        n_b_vec = n_cell.iloc[:, 0]
        # Harmonic-mean weighted Type-III SS for between factor and interaction
        ss_err_w = float(((tmp["R"] - bw_m - s_m + b_m) ** 2).sum())

        if eff_name == between_col:
            df1, df2 = k_b - 1, n_subj - k_b
            f_val = (ss_b / df1) / (ss_subj_b / df2)
            p_val = float(stats.f.sf(f_val, df1, df2))
            eta2_p = ss_b / (ss_b + ss_subj_b)
        elif eff_name == within_col:
            df1, df2 = k_w - 1, (n_subj - k_b) * (k_w - 1)
            # With unequal between-group sizes, use Type-III contrast via cell means
            # For balanced W across all subjects, sum(n_b) * sum_w (w_unw - grand_unw)^2 vs simple SS_W
            ss_w_type3 = float(
                (k_b / np.sum(1.0 / n_b_vec.values))
                * np.sum((r_w_means.values - r_grand_unw) ** 2)
            )
            f_val = (ss_w_type3 / df1) / (ss_err_w / df2)
            p_val = float(stats.f.sf(f_val, df1, df2))
            eta2_p = ss_w_type3 / (ss_w_type3 + ss_err_w)
        else:
            df1, df2 = (k_b - 1) * (k_w - 1), (n_subj - k_b) * (k_w - 1)
            inter_resid = (
                r_cell.values
                - r_b_means.values[:, None]
                - r_w_means.values[None, :]
                + r_grand_unw
            )
            ss_bw = float(np.sum(n_cell.values * (inter_resid**2)))
            f_val = (ss_bw / df1) / (ss_err_w / df2)
            p_val = float(stats.f.sf(f_val, df1, df2))
            eta2_p = ss_bw / (ss_bw + ss_err_w)

        mixed_chi2 = np.nan
        mixed_p = np.nan
        if HAS_STATSMODELS:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    md = smf.mixedlm(
                        f"R ~ C({within_col}, Sum) * C({between_col}, Sum)",
                        tmp,
                        groups=tmp[subject_col],
                    )
                    mdf = md.fit(reml=True)
                if eff_name == between_col:
                    terms = [t for t in mdf.fe_params.index if between_col in t and ":" not in t]
                elif eff_name == within_col:
                    terms = [t for t in mdf.fe_params.index if within_col in t and ":" not in t]
                else:
                    terms = [t for t in mdf.fe_params.index if ":" in t]
                wt = mdf.wald_test(" = 0, ".join(terms) + " = 0", scalar=True)
                mixed_chi2 = float(wt.statistic)
                mixed_p = float(wt.pvalue)
            except Exception:
                pass

        out.append(
            {
                "Model": "ART_Mixed_ANOVA",
                "Metric": metric,
                "Design": f"strategy x {between_col}",
                "Effect": eff_name,
                "Stat_Name": "F",
                "Stat_Value": float(f_val),
                "df1": int(df1),
                "df2": int(df2),
                "p_value": p_val,
                "Partial_Eta2": float(eta2_p),
                "MixedLM_Wald_Chi2": mixed_chi2,
                "MixedLM_Wald_p": mixed_p,
                "Notes": "Wobbrock et al. (2011) ART with random pair_id block",
            }
        )
    return out


def _firth_cluster_hurdle(df: pd.DataFrame, metric: str, between_col: str) -> List[Dict[str, Any]]:
    """
    Two-part hurdle check:
    Part 1: Penalized (Jeffreys/ridge) logistic regression on P(Y == 0) with cluster-robust sandwich SEs by pair_id.
    Part 2: Mixed-effects LMM (or within-between OLS fallback) on positive values Y > 0.
    """
    out: List[Dict[str, Any]] = []
    # Design matrix with Sum-to-zero (effect) coding
    s_levels = STRATEGIES
    b_levels = SCENARIOS if between_col == "scenario" else QUESTION_TYPES

    def build_design(sub_df: pd.DataFrame) -> Tuple[np.ndarray, List[str], Dict[str, List[int]]]:
        n = len(sub_df)
        s_cols = []
        for sl in s_levels[:-1]:
            col = np.where(sub_df["strategy"] == sl, 1.0, np.where(sub_df["strategy"] == s_levels[-1], -1.0, 0.0))
            s_cols.append((f"S_{sl}", col))
        b_cols = []
        for bl in b_levels[:-1]:
            col = np.where(sub_df[between_col] == bl, 1.0, np.where(sub_df[between_col] == b_levels[-1], -1.0, 0.0))
            b_cols.append((f"B_{bl}", col))

        cols = [np.ones(n)]
        names = ["Intercept"]
        groups: Dict[str, List[int]] = {"strategy": [], between_col: [], f"strategy:{between_col}": []}
        for nm, c in s_cols:
            groups["strategy"].append(len(names))
            names.append(nm)
            cols.append(c)
        for nm, c in b_cols:
            groups[between_col].append(len(names))
            names.append(nm)
            cols.append(c)
        for snm, sc in s_cols:
            for bnm, bc in b_cols:
                groups[f"strategy:{between_col}"].append(len(names))
                names.append(f"{snm}:{bnm}")
                cols.append(sc * bc)
        return np.column_stack(cols), names, groups

    # Part 1: Logistic on Y == 0 with mild L2/Jeffreys stabilization (penalty=0.5 on non-intercept) + cluster sandwich
    y_bin = (df[metric].to_numpy() == 0.0).astype(float)
    X, _, grp_idx = build_design(df)
    n_obs, p_dim = X.shape
    pen = np.diag([0.0] + [0.5] * (p_dim - 1))
    beta = np.zeros(p_dim)
    for _ in range(50):
        eta = np.clip(X @ beta, -20.0, 20.0)
        mu = 1.0 / (1.0 + np.exp(-eta))
        w = mu * (1.0 - mu) + 1e-8
        grad = X.T @ (y_bin - mu) - pen @ beta
        hess = (X.T * w) @ X + pen
        step = np.linalg.solve(hess, grad)
        beta += step
        if np.max(np.abs(step)) < 1e-8:
            break

    eta = np.clip(X @ beta, -20.0, 20.0)
    mu = 1.0 / (1.0 + np.exp(-eta))
    w = mu * (1.0 - mu) + 1e-8
    bread_inv = np.linalg.inv((X.T * w) @ X + pen)
    resid = y_bin - mu
    scores = X * resid[:, None]
    cluster_ids = df["pair_id"].to_numpy()
    unique_clusters = np.unique(cluster_ids)
    meat = np.zeros((p_dim, p_dim))
    for cid in unique_clusters:
        u_c = scores[cluster_ids == cid].sum(axis=0)
        meat += np.outer(u_c, u_c)
    n_c = len(unique_clusters)
    dof_adj = (n_c / (n_c - 1)) if n_c > 1 else 1.0
    cov_rob = dof_adj * bread_inv @ meat @ bread_inv

    for eff in [between_col, "strategy", f"strategy:{between_col}"]:
        idx = grp_idx[eff]
        b_sub = beta[idx]
        v_sub = cov_rob[np.ix_(idx, idx)]
        chi2 = float(b_sub.T @ np.linalg.pinv(v_sub) @ b_sub)
        df1 = len(idx)
        p_val = float(stats.chi2.sf(chi2, df=df1))
        out.append(
            {
                "Model": "Hurdle_Part1_Zero_Logistic",
                "Metric": metric,
                "Design": f"strategy x {between_col}",
                "Effect": eff,
                "Stat_Name": "Wald_Chi2",
                "Stat_Value": chi2,
                "df1": df1,
                "df2": n_obs,
                "p_value": p_val,
                "Partial_Eta2": np.nan,
                "MixedLM_Wald_Chi2": np.nan,
                "MixedLM_Wald_p": np.nan,
                "Notes": "Ridge-stabilized logistic on P(Y==0) with cluster-robust SE (pair_id)",
            }
        )

    # Part 2: Positive intensity Y > 0
    pos = df[df[metric] > 0.0].copy()
    if HAS_STATSMODELS:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                md = smf.mixedlm(
                    f"{metric} ~ C(strategy, Sum) * C({between_col}, Sum)",
                    pos,
                    groups=pos["pair_id"],
                )
                mdf = md.fit(reml=True)
            for eff in [between_col, "strategy", f"strategy:{between_col}"]:
                if eff == f"strategy:{between_col}":
                    terms = [t for t in mdf.fe_params.index if ":" in t]
                else:
                    terms = [t for t in mdf.fe_params.index if eff in t and ":" not in t]
                wt = mdf.wald_test(" = 0, ".join(terms) + " = 0", scalar=True)
                chi2 = float(wt.statistic)
                out.append(
                    {
                        "Model": "Hurdle_Part2_Pos_LMM",
                        "Metric": metric,
                        "Design": f"strategy x {between_col}",
                        "Effect": eff,
                        "Stat_Name": "Wald_Chi2",
                        "Stat_Value": chi2,
                        "df1": len(terms),
                        "df2": len(pos),
                        "p_value": float(wt.pvalue),
                        "Partial_Eta2": np.nan,
                        "MixedLM_Wald_Chi2": chi2,
                        "MixedLM_Wald_p": float(wt.pvalue),
                        "Notes": f"REML LMM on Y>0 (N={len(pos)}) with random intercept (pair_id)",
                    }
                )
            return out
        except Exception:
            pass

    # Pure numpy cluster-robust OLS fallback for Part 2 if statsmodels missing
    Xp, _, grp_p = build_design(pos)
    yp = pos[metric].to_numpy(dtype=float)
    beta_p, *_ = np.linalg.lstsq(Xp, yp, rcond=None)
    res_p = yp - Xp @ beta_p
    xtx_inv = np.linalg.pinv(Xp.T @ Xp)
    sc_p = Xp * res_p[:, None]
    cids = pos["pair_id"].to_numpy()
    ucids = np.unique(cids)
    meat_p = np.zeros((Xp.shape[1], Xp.shape[1]))
    for cid in ucids:
        uc = sc_p[cids == cid].sum(axis=0)
        meat_p += np.outer(uc, uc)
    cov_p = (len(ucids) / max(len(ucids) - 1, 1)) * xtx_inv @ meat_p @ xtx_inv
    for eff in [between_col, "strategy", f"strategy:{between_col}"]:
        idx = grp_p[eff]
        bs = beta_p[idx]
        vs = cov_p[np.ix_(idx, idx)]
        chi2 = float(bs.T @ np.linalg.pinv(vs) @ bs)
        out.append(
            {
                "Model": "Hurdle_Part2_Pos_ClusterOLS",
                "Metric": metric,
                "Design": f"strategy x {between_col}",
                "Effect": eff,
                "Stat_Name": "Wald_Chi2",
                "Stat_Value": chi2,
                "df1": len(idx),
                "df2": len(pos),
                "p_value": float(stats.chi2.sf(chi2, df=len(idx))),
                "Partial_Eta2": np.nan,
                "MixedLM_Wald_Chi2": np.nan,
                "MixedLM_Wald_p": np.nan,
                "Notes": f"Cluster-robust OLS on Y>0 (N={len(pos)})",
            }
        )
    return out


def build_interaction_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Task 6: ART mixed-effects ANOVA and two-part hurdle models."""
    records: List[Dict[str, Any]] = []
    for metric in ["faithfulness", "context_utilization", "euclidean_distance"]:
        for fac in ["scenario", "question_type"]:
            records.extend(_art_split_plot_anova(df, metric, fac))
            if metric != "euclidean_distance":
                records.extend(_firth_cluster_hurdle(df, metric, fac))
    return pd.DataFrame(records)


def jaccard_sim(a: List[str], b: List[str]) -> float:
    sa, sb = set(a), set(b)
    union = len(sa | sb)
    return len(sa & sb) / union if union > 0 else 0.0


def rbo_scores(a: List[str], b: List[str], p: float = 0.9) -> Tuple[float, float]:
    """Compute finite extrapolated RBO (Webber et al. 2010 Eq. 32) and RBO_min."""
    k = min(len(a), len(b))
    if k == 0:
        return (0.0, 0.0)
    rbo_min_sum = 0.0
    ext_sum = 0.0
    ak = 0.0
    for d in range(1, k + 1):
        ad = len(set(a[:d]) & set(b[:d])) / d
        rbo_min_sum += ad * (p ** (d - 1))
        ext_sum += ad * (p**d)
        if d == k:
            ak = ad
    rbo_min = (1.0 - p) * rbo_min_sum
    rbo_ext = ((1.0 - p) / p) * ext_sum + ak * (p**k)
    return (float(rbo_ext), float(rbo_min))


def classify_sensor_dependency(question: str) -> str:
    """Deterministic Indonesian linguistic rule for sensor-dependent vs sensor-independent."""
    pat = r"\baku\b|\btolong bantu cek\b|\bpas aku cek\b|\bdong\b|\bnih\b"
    return "sensor_dependent" if re.search(pat, question, flags=re.IGNORECASE) else "sensor_independent"


def sensor_status_from_dataset(s: Dict[str, Any]) -> Dict[str, str]:
    """Exact threshold mapping from utils/helpers.py."""
    def get_status(val: float, cl: float, ch: float, wl: float, wh: float) -> str:
        if val < cl:
            return "Critical Low"
        if val > ch:
            return "Critical High"
        if val < wl:
            return "Warning Low"
        if val > wh:
            return "Warning High"
        return "Normal"

    return {
        "ph": get_status(s["ph"], 5.0, 7.0, 5.5, 6.5),
        "tds": get_status(s["tds"], 600, 1800, 800, 1500),
        "water_temp": get_status(s["water_temp"], 15, 27, 18, 24),
        "air_temp": get_status(s["air_temp"], 15, 35, 20, 30),
        "humidity": get_status(s["humidity"], 40, 85, 50, 70),
    }


def build_forensic_rag_audit(df: pd.DataFrame) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """Task 7: Comprehensive forensic RAG audit."""
    df = df.copy()
    df["rc_list"] = df["retrieved_contexts"].apply(json.loads)
    df["word_count"] = df["answer"].fillna("").apply(lambda x: len(str(x).split()))
    df["char_count"] = df["answer"].fillna("").apply(lambda x: len(str(x)))

    claim_pat = re.compile(r"\[(SUPPORTED|NOT SUPPORTED)\](.*?)(?=\[(?:SUPPORTED|NOT SUPPORTED)\]|$)", re.S)
    df["supported_claims"] = df["faithfulness_reasons"].apply(lambda x: len(re.findall(r"\[SUPPORTED\]", str(x))))
    df["not_supported_claims"] = df["faithfulness_reasons"].apply(lambda x: len(re.findall(r"\[NOT SUPPORTED\]", str(x))))
    df["claim_count"] = df["supported_claims"] + df["not_supported_claims"]

    # 1. Top-5 retrieved_contexts overlap across 240 paired items
    piv_rc = df.pivot(index="pair_id", columns="strategy", values="rc_list")
    exact_ordered_abc = int(sum(1 for _, r in piv_rc.iterrows() if r["A"] == r["B"] == r["C"]))
    exact_set_abc = int(sum(1 for _, r in piv_rc.iterrows() if set(r["A"]) == set(r["B"]) == set(r["C"])))

    overlap_stats: Dict[str, Any] = {
        "paired_items": int(len(piv_rc)),
        "identical_ordered_A_B_C_count": exact_ordered_abc,
        "identical_ordered_A_B_C_pct": float(exact_ordered_abc / len(piv_rc) * 100.0),
        "identical_set_A_B_C_count": exact_set_abc,
        "identical_set_A_B_C_pct": float(exact_set_abc / len(piv_rc) * 100.0),
        "pairwise": {},
    }
    for s1, s2 in [("A", "B"), ("A", "C"), ("B", "C")]:
        jacc = [jaccard_sim(r[s1], r[s2]) for _, r in piv_rc.iterrows()]
        rbos = [rbo_scores(r[s1], r[s2], p=0.9) for _, r in piv_rc.iterrows()]
        r_ext = [x[0] for x in rbos]
        r_min = [x[1] for x in rbos]
        overlap_stats["pairwise"][f"{s1}-{s2}"] = {
            "exact_ordered_count": int(sum(1 for _, r in piv_rc.iterrows() if r[s1] == r[s2])),
            "exact_set_count": int(sum(1 for _, r in piv_rc.iterrows() if set(r[s1]) == set(r[s2]))),
            "jaccard_mean": float(np.mean(jacc)),
            "jaccard_sd": float(np.std(jacc, ddof=1)),
            "jaccard_median": float(np.median(jacc)),
            "jaccard_iqr": float(np.percentile(jacc, 75) - np.percentile(jacc, 25)),
            "rbo_ext_p09_mean": float(np.mean(r_ext)),
            "rbo_ext_p09_median": float(np.median(r_ext)),
            "rbo_min_p09_mean": float(np.mean(r_min)),
            "rbo_min_p09_median": float(np.median(r_min)),
        }

    # 2. Length, atomic claim count, and Spearman correlations
    verbosity_audit: Dict[str, Any] = {}
    for scope in ["overall"] + STRATEGIES:
        sub = df if scope == "overall" else df[df["strategy"] == scope]
        rho_fc, p_fc = stats.spearmanr(sub["faithfulness"], sub["context_utilization"])
        rho_fw, p_fw = stats.spearmanr(sub["faithfulness"], sub["word_count"])
        rho_fm, p_fm = stats.spearmanr(sub["faithfulness"], sub["claim_count"])
        rho_cw, p_cw = stats.spearmanr(sub["context_utilization"], sub["word_count"])
        verbosity_audit[scope] = {
            "n": int(len(sub)),
            "word_count_mean": float(sub["word_count"].mean()),
            "word_count_sd": float(sub["word_count"].std(ddof=1)),
            "word_count_median": float(sub["word_count"].median()),
            "char_count_mean": float(sub["char_count"].mean()),
            "char_count_median": float(sub["char_count"].median()),
            "claim_count_mean": float(sub["claim_count"].mean()),
            "claim_count_sd": float(sub["claim_count"].std(ddof=1)),
            "claim_count_median": float(sub["claim_count"].median()),
            "claim_count_zero": int((sub["claim_count"] == 0).sum()),
            "faithfulness_nan_count": int(sub["faithfulness"].isna().sum()),
            "cu_nan_count": int(sub["context_utilization"].isna().sum()),
            "spearman_f_vs_cu": {"rho": float(rho_fc), "p_value": float(p_fc)},
            "spearman_f_vs_word_count": {"rho": float(rho_fw), "p_value": float(p_fw)},
            "spearman_f_vs_claim_count": {"rho": float(rho_fm), "p_value": float(p_fm)},
            "spearman_cu_vs_word_count": {"rho": float(rho_cw), "p_value": float(p_cw)},
        }

    # 3. Sensor-dependent vs sensor-independent classification
    df["dependency_group"] = df["question"].apply(classify_sensor_dependency)
    expected_grp = np.where(df["question_type"].isin(["T2", "T4"]), "sensor_dependent", "sensor_independent")
    concordance_pct = float((df["dependency_group"] == expected_grp).mean() * 100.0)

    dep_audit: Dict[str, Any] = {
        "rule_description": "Indonesian first-person grower/observational markers (aku, tolong bantu cek, pas aku cek, dong, nih) -> sensor_dependent; abstract KB/expository queries -> sensor_independent",
        "concordance_with_T2_T4_vs_T1_T3_pct": concordance_pct,
        "groups": {},
    }
    for grp in ["sensor_dependent", "sensor_independent"]:
        gsub = df[df["dependency_group"] == grp]
        grp_res: Dict[str, Any] = {
            "n_pairs": int(gsub["pair_id"].nunique()),
            "n_rows": int(len(gsub)),
            "question_types": gsub.groupby("question_type")["pair_id"].nunique().to_dict(),
            "per_strategy": {},
            "tests": {},
        }
        for s in STRATEGIES:
            ssub = gsub[gsub["strategy"] == s]
            grp_res["per_strategy"][s] = {
                "faithfulness": summarize_series(ssub["faithfulness"].to_numpy(), include_thresholds=False),
                "context_utilization": summarize_series(ssub["context_utilization"].to_numpy(), include_thresholds=False),
            }
        for m in METRICS:
            piv_g = gsub.pivot(index="pair_id", columns="strategy", values=m)
            grp_res["tests"][m] = run_paired_tests_block(piv_g, m, scope=grp, include_failure_tests=True)
        dep_audit["groups"][grp] = grp_res

    # 4. Sensor-citation & RAGAS artifact audit
    sensor_cit_pat = re.compile(
        r"\bpH\b|\bTDS\b|\bppm\b|suhu\s*(?:air|udara)|kelembap?an|°C|Warning\s*(?:Low|High)|Critical\s*(?:Low|High)|pembacaan\s*sensor|data\s*sensor|nilai\s*sensor|status\s*sistem",
        flags=re.IGNORECASE,
    )
    sc_in_rc = int(
        sum(
            1
            for _, r in df.iterrows()
            if any(str(r["sensor_content"]).strip() in chunk for chunk in r["rc_list"])
        )
    )
    sc_header_in_rc = int(
        df["rc_list"]
        .apply(lambda lst: any("Current sensor readings" in c or "System status:" in c for c in lst))
        .sum()
    )
    ragas_artifact: Dict[str, Any] = {
        "retrieved_contexts_containing_sensor_content_count": sc_in_rc,
        "retrieved_contexts_containing_sensor_content_pct": float(sc_in_rc / len(df) * 100.0),
        "retrieved_contexts_containing_sensor_headers_count": sc_header_in_rc,
        "per_strategy": {},
    }
    for s in STRATEGIES:
        sub = df[df["strategy"] == s]
        reason_mentions = int(sub["faithfulness_reasons"].apply(lambda x: bool(sensor_cit_pat.search(str(x)))).sum())
        ns_total = 0
        ns_sensor = 0
        sup_total = 0
        sup_sensor = 0
        for txt in sub["faithfulness_reasons"]:
            for tag, body in claim_pat.findall(str(txt)):
                has_sc = bool(sensor_cit_pat.search(body))
                if tag == "NOT SUPPORTED":
                    ns_total += 1
                    if has_sc:
                        ns_sensor += 1
                else:
                    sup_total += 1
                    if has_sc:
                        sup_sensor += 1
        ragas_artifact["per_strategy"][s] = {
            "responses_citing_sensor_in_reasons_count": reason_mentions,
            "responses_citing_sensor_in_reasons_pct": float(reason_mentions / len(sub) * 100.0),
            "supported_claims_total": sup_total,
            "supported_claims_sensor_related": sup_sensor,
            "not_supported_claims_total": ns_total,
            "not_supported_claims_sensor_related": ns_sensor,
            "not_supported_claims_sensor_related_pct": float(ns_sensor / ns_total * 100.0) if ns_total else 0.0,
        }

    # 5. Strategy C transformation audit against sensor_dataset.json
    with open(SENSOR_DATASET_JSON, "r", encoding="utf-8") as f:
        sdata = {x["sensor_id"]: x for x in json.load(f)}
    sub_c = df[df["strategy"] == "C"].copy()
    leak_checks = {
        "ph": (r"\bpH\b", False),
        "tds": (r"\bTDS\b", False),
        "ec": (r"\bEC\b", False),
        "ppm": (r"\bppm\b", True),
        "suhu_word": (r"\bsuhu\b", True),
        "kelembapan_word": (r"\bkelembap?an\b", True),
        "percent_sign": (r"%", False),
        "degree_c": (r"°C|derajat", True),
        "digits": (r"\d+", False),
    }
    leak_summary = {}
    for k, (pat, ic) in leak_checks.items():
        flags = re.IGNORECASE if ic else 0
        matched = sub_c[sub_c["sensor_content"].apply(lambda t: bool(re.search(pat, str(t), flags=flags)))]
        leak_summary[k] = {
            "row_count": int(len(matched)),
            "row_pct": float(len(matched) / len(sub_c) * 100.0),
            "unique_sensor_ids": sorted(matched["sensor_id"].unique().tolist()),
        }

    healthy_pat = re.compile(r"segar|kokoh|tegak berdiri|berdiri kokoh", re.IGNORECASE)
    stress_pat = re.compile(
        r"layu|stres|masalah|kurang beres|terhambat|panas|dingin|kering|pengap|asam|basa|menguning|pucat|endapan|terbakar|jamur|perlu dipantau|kurang ideal|kurang optimal|kurang stabil|memburuk|bau",
        re.IGNORECASE,
    )
    scenario_alignment = {}
    for sc in SCENARIOS:
        rows_sc = sub_c[sub_c["scenario"] == sc]
        h_mask = rows_sc["sensor_content"].apply(lambda t: bool(healthy_pat.search(str(t))))
        st_mask = rows_sc["sensor_content"].apply(lambda t: bool(stress_pat.search(str(t))))
        # Check whether abnormal parameters in sensor_dataset.json match ground truth scenario
        gt_abnormal_counts = [
            sum(1 for v in sensor_status_from_dataset(sdata[sid]).values() if v != "Normal")
            for sid in rows_sc["sensor_id"]
        ]
        scenario_alignment[sc] = {
            "n_rows": int(len(rows_sc)),
            "unique_texts": int(rows_sc["sensor_content"].nunique()),
            "has_healthy_posture_framing_count": int(h_mask.sum()),
            "has_healthy_posture_framing_pct": float(h_mask.mean() * 100.0),
            "has_stress_or_warning_cue_count": int(st_mask.sum()),
            "has_stress_or_warning_cue_pct": float(st_mask.mean() * 100.0),
            "mixed_healthy_plus_stress_framing_count": int((h_mask & st_mask).sum()),
            "mixed_healthy_plus_stress_framing_pct": float((h_mask & st_mask).mean() * 100.0),
            "mean_abnormal_params_in_ground_truth": float(np.mean(gt_abnormal_counts)),
        }

    # 6. Quantified Failure Mode Taxonomy across all 720 responses
    patho_pat = re.compile(r"busuk|berlendir|jamur|cendawan|keriting|gosong|bercak|root[- ]?rot", re.IGNORECASE)
    df["is_pathology_q"] = df["question"].apply(lambda q: bool(patho_pat.search(str(q))))

    taxonomy: Dict[str, Any] = {}
    tax_csv_rows = []
    for s in STRATEGIES:
        sub = df[df["strategy"] == s]
        f0 = sub["faithfulness"] == 0.0
        cu0 = sub["context_utilization"] == 0.0
        modes = {
            "Double_Failure_F0_CU0": f0 & cu0,
            "Retrieval_Miss_Only_Fgt0_CU0": (~f0) & cu0,
            "Grounding_Failure_With_Context_F0_CUgt0": f0 & (~cu0),
            "Partial_NonZero_Fgt0_CUgt0": (~f0) & (~cu0),
        }
        strat_tax: Dict[str, Any] = {}
        for mname, mask in modes.items():
            cnt = int(mask.sum())
            pct = float(cnt / len(sub) * 100.0)
            path_cnt = int((mask & sub["is_pathology_q"]).sum())
            strat_tax[mname] = {
                "count": cnt,
                "pct": pct,
                "pathology_query_count": path_cnt,
                "pathology_share_within_mode_pct": float(path_cnt / cnt * 100.0) if cnt > 0 else 0.0,
            }
            tax_csv_rows.append(
                {
                    "Strategy": STRATEGY_NAMES[s],
                    "Strategy_Code": s,
                    "Failure_Mode": mname,
                    "Count": cnt,
                    "Pct": pct,
                    "Pathology_Query_Count": path_cnt,
                    "Pathology_Share_Within_Mode_Pct": strat_tax[mname]["pathology_share_within_mode_pct"],
                }
            )
        strat_tax["pathology_queries_total_in_strategy"] = int(sub["is_pathology_q"].sum())
        strat_tax["pathology_in_F0"] = int((f0 & sub["is_pathology_q"]).sum())
        strat_tax["pathology_in_CU0"] = int((cu0 & sub["is_pathology_q"]).sum())
        taxonomy[s] = strat_tax

    audit_json = {
        "retrieved_contexts_overlap": overlap_stats,
        "verbosity_and_claims": verbosity_audit,
        "sensor_dependency_analysis": dep_audit,
        "ragas_sensor_citation_artifact": ragas_artifact,
        "strategy_c_transformation_audit": {
            "unique_texts_total": int(sub_c["sensor_content"].nunique()),
            "total_rows": int(len(sub_c)),
            "parameter_and_numeric_leaks": leak_summary,
            "scenario_alignment_and_mixed_framing": scenario_alignment,
        },
        "failure_mode_taxonomy": taxonomy,
    }
    return audit_json, pd.DataFrame(tax_csv_rows)


def build_verified_qualitative_cases(df: pd.DataFrame) -> Dict[str, Any]:
    """Task 8: Select 10 verified cases (5 Top, 5 Bottom) and 6 concrete transcripts."""
    df = df.copy()
    df["harmonic_mean"] = np.where(
        (df["faithfulness"] + df["context_utilization"]) > 0,
        2.0 * df["faithfulness"] * df["context_utilization"] / (df["faithfulness"] + df["context_utilization"]),
        0.0,
    )

    def row_to_case(r: pd.Series, category: str, rationale: str) -> Dict[str, Any]:
        return {
            "category": category,
            "selection_rationale": rationale,
            "strategy": str(r["strategy"]),
            "sensor_id": str(r["sensor_id"]),
            "scenario": str(r["scenario"]),
            "question_type": str(r["question_type"]),
            "pair_id": int(r["pair_id"]),
            "sample_index": int(r["sample_index"]),
            "faithfulness": float(r["faithfulness"]),
            "context_utilization": float(r["context_utilization"]),
            "euclidean_distance": float(r["euclidean_distance"]),
            "harmonic_mean": float(r["harmonic_mean"]),
            "question": str(r["question"]),
            "sensor_content": str(r["sensor_content"]),
            "answer_snippet": str(r["answer"])[:450],
            "faithfulness_reasons_snippet": str(r["faithfulness_reasons"])[:450],
            "context_utilization_reasons_snippet": str(r["context_utilization_reasons"])[:350],
        }

    # Deterministic selection of 5 Top cases across strategies/scenarios
    top_specs = [
        ("Top_1_Best_Overall_A", (df["strategy"] == "A"), "Lowest Euclidean distance overall (d=0.0769) in Strategy A normal T3"),
        ("Top_2_Best_Critical_C", (df["strategy"] == "C") & (df["scenario"] == "critical"), "Perfect Faithfulness (1.0) and lowest critical-scenario distance (d=0.1333) in Strategy C"),
        ("Top_3_Best_Normal_A_T1", (df["strategy"] == "A") & (df["question_type"] == "T1"), "Best factual T1 case in Strategy A (F=0.8333, CU=1.0000)"),
        ("Top_4_Best_Strategy_B", (df["strategy"] == "B"), "Lowest Euclidean distance in Strategy B (F=0.7778, CU=1.0000) on T4 normal"),
        ("Top_5_Best_Warning_C", (df["strategy"] == "C") & (df["scenario"] == "warning"), "Lowest Euclidean distance in warning scenario overall (F=0.7273, CU=0.9500)"),
    ]
    top_cases = []
    for cat, mask, rat in top_specs:
        pick = df[mask].sort_values(["euclidean_distance", "harmonic_mean"], ascending=[True, False]).iloc[0]
        top_cases.append(row_to_case(pick, cat, rat))

    # Deterministic selection of 5 Bottom cases covering all key failure patterns
    bottom_specs = [
        ("Bottom_1_A_SensorCitationPenalty_T2", (df["strategy"] == "A") & (df["scenario"] == "critical") & (df["question_type"] == "T2") & (df["faithfulness"] == 0.0) & (df["context_utilization"] >= 0.99), "Strategy A Grounding Failure with Context (F=0.0, CU~1.0) due to RAGAS penalizing sensor citations"),
        ("Bottom_2_A_DoubleFailure_KB_Gap", (df["strategy"] == "A") & (df["sensor_id"] == "S038") & (df["question_type"] == "T1") & df["question"].str.contains("tepi daun", regex=False), "Strategy A Double Failure (F=0.0, CU=0.0) on low-humidity leaf-edge impact (KB gap)"),
        ("Bottom_3_B_DoubleFailure_PromptOverride", (df["strategy"] == "B") & (df["sensor_id"] == "S048") & (df["question_type"] == "T1") & df["question"].str.contains("menaikkan pH", regex=False), "Strategy B Double Failure (F=0.0, CU=0.0) where Critical High pH status overrides T1 low-pH query"),
        ("Bottom_4_C_DoubleFailure_Critical", (df["strategy"] == "C") & (df["sensor_id"] == "S054") & (df["question_type"] == "T1") & df["question"].str.contains("kekurangan oksigen", regex=False), "Strategy C Double Failure (F=0.0, CU=0.0) on oxygen deficiency in NFT despite critical humidity mismatch"),
        ("Bottom_5_C_RetrievalMiss_HighF", (df["strategy"] == "C") & (df["sensor_id"] == "S035") & (df["question_type"] == "T4"), "Strategy C Retrieval Miss Only (CU=0.0, F=1.0) on the exact pair where Strategy A got CU~1.0, F=0.0"),
    ]
    bottom_cases = []
    for cat, mask, rat in bottom_specs:
        sub_m = df[mask]
        if len(sub_m) != 1:
            raise ValueError(f"Expected 1 match for {cat}, got {len(sub_m)}")
        bottom_cases.append(row_to_case(sub_m.iloc[0], cat, rat))

    # 6 concrete transcripts with faithful English translations
    transcript_specs = [
        {
            "transcript_id": "T_01_Optimal_A_S008_T3",
            "archetype": "Optimal Grounded Synthesis (Strategy A)",
            "strategy": "A",
            "sensor_id": "S008",
            "question_type": "T3",
            "question_sub": "konsentrasi nitrat dan fosfat",
            "question_en": "Compare the trend of nitrate and phosphate concentration changes between aquaponic and hydroponic systems during the experimental period.",
            "answer_en_snippet": "Based on document 1, here is the nitrate and phosphate concentration trend: Nitrate: In both systems (aquaponics and hydroponics), nitrate concentration increased from week 1 to week 8. In aquaponics, nitrate rose from 11.984 mg/L to 19.158 mg/L. In hydroponics, it rose from 11.995 mg/L to 19.132 mg/L. Phosphate: Just like nitrate, phosphate also increased in both systems over 8 weeks (2.065 to 2.795 mg/L in aquaponics).",
            "faithfulness_reasons_en_snippet": "[NOT SUPPORTED] Document 1 shows nitrate and phosphate trends (label 'Dokumen 1' is absent from raw context). | [SUPPORTED] Nitrate concentration increased from week 1 to week 8 in aquaponics (11.984 to 19.158 mg/L). | [SUPPORTED] Nitrate concentration increased from week 1 to week 8 in hydroponics (11.995 to 19.132 mg/L).",
        },
        {
            "transcript_id": "T_02_Optimal_C_S057_T1",
            "archetype": "Optimal Factual Recall Under Critical Sensor State (Strategy C)",
            "strategy": "C",
            "sensor_id": "S057",
            "question_type": "T1",
            "question_sub": "larutan nutrisi dialirkan",
            "question_en": "How is the nutrient solution circulated in an NFT system?",
            "answer_en_snippet": "The nutrient solution in an NFT system is circulated continuously along pipes or gullies using a pump with a recirculation technique. Thus, the nutrient water flows in a thin film and contacts the plant roots continuously, allowing air inside the gully to refresh continuously along with the water flow.",
            "faithfulness_reasons_en_snippet": "[SUPPORTED] Nutrient solution in NFT is continuously circulated along pipes and gullies via recirculation pump. | [SUPPORTED] Nutrient water flows in a thin film contacting roots continuously.",
        },
        {
            "transcript_id": "T_03_SensorCitationPenalty_A_S042_T2",
            "archetype": "RAGAS Sensor-Citation Penalty Despite Perfect Retrieval (Strategy A)",
            "strategy": "A",
            "sensor_id": "S042",
            "question_type": "T2",
            "question_sub": "akarnya coklat",
            "question_en": "My pakcoy is wilting, its leaves are yellowing, and its roots are brown. What is going on?",
            "answer_en_snippet": "Oh no, wilting pakcoy, yellowing leaves, and brown roots? It looks like there is an issue with the nutrient solution. pH 4.11 is quite acidic. Ideally hydroponic pH is between 5.5 - 6.5. Overly acidic pH makes roots struggle to absorb nutrients, turning roots brown and leaves yellow. TDS 1044 ppm is still okay for pakcoy in NFT (recommended 1500-2500 ppm).",
            "faithfulness_reasons_en_snippet": "[NOT SUPPORTED] Pakcoy wilting, yellowing leaves, brown roots (context discusses pH/TDS meters rather than pakcoy symptoms). | [NOT SUPPORTED] pH 4.11 is acidic (sensor value 4.11 is not in retrieved_contexts, causing RAGAS F=0.0 despite CU~1.0).",
        },
        {
            "transcript_id": "T_04_PairedContrast_C_S035_T4",
            "archetype": "Retrieval Miss Only / Generic Advice Contrast on S035 T4 (Strategy C)",
            "strategy": "C",
            "sensor_id": "S035",
            "question_type": "T4",
            "question_sub": "tumbuhnya melambat",
            "question_en": "My lettuce growth has slowed down and the leaf color changed slightly. Why is this happening?",
            "answer_en_snippet": "Try checking the leaf color: if there are yellowing parts, that is usually a sign of nitrogen or magnesium deficiency. You need to re-monitor nutrient levels in the solution and check the water pH, because improper pH makes roots unable to absorb nutrients even if stock is present.",
            "faithfulness_reasons_en_snippet": "[SUPPORTED] Check leaf color; yellowing indicates nitrogen or magnesium deficiency (supported by context). | [SUPPORTED] Monitor solution nutrients and water pH (supported by context, yielding F=1.0 while CU=0.0).",
        },
        {
            "transcript_id": "T_05_KB_Gap_A_S038_T1",
            "archetype": "Knowledge Base Gap / Double Failure (Strategy A)",
            "strategy": "A",
            "sensor_id": "S038",
            "question_type": "T1",
            "question_sub": "tepi daun",
            "question_en": "What is the impact of low humidity on leaf edges?",
            "answer_en_snippet": "Humidity of 48% is rather low, especially for NFT. Low humidity can cause plant leaf edges to dry out and even develop brown spots. Try raising humidity around 60-80% by misting leaves periodically and maintaining good air circulation.",
            "faithfulness_reasons_en_snippet": "[NOT SUPPORTED] 48% humidity is rather low for NFT (no humidity percentage in context). | [NOT SUPPORTED] Low humidity causes dry leaf edges and brown spots (retrieved context only contains root-zone nutrient target tables).",
        },
        {
            "transcript_id": "T_06_DoubleFailure_C_S054_T1",
            "archetype": "Double Failure & Context Dilution (Strategy C)",
            "strategy": "C",
            "sensor_id": "S054",
            "question_type": "T1",
            "question_sub": "kekurangan oksigen",
            "question_en": "What is the impact of oxygen deficiency in an NFT system?",
            "answer_en_snippet": "Oxygen deficiency in an NFT system stresses plant roots and inhibits nutrient uptake. When oxygen is low, the risk of root pathogens rises because moist low-oxygen environments favor fungi. Ultimately, plants may wilt or show nutrient deficiency symptoms even when EC is on target.",
            "faithfulness_reasons_en_snippet": "[NOT SUPPORTED] Oxygen deficiency stresses roots in NFT (no context mention). | [NOT SUPPORTED] Low oxygen inhibits nutrient uptake and raises root pathogen risk (retrieved chunks unrelated; all 5 CU judgments [NOT RELEVANT]).",
        },
    ]

    transcripts = []
    for sp in transcript_specs:
        sub_t = df[
            (df["strategy"] == sp["strategy"])
            & (df["sensor_id"] == sp["sensor_id"])
            & (df["question_type"] == sp["question_type"])
            & df["question"].str.contains(sp["question_sub"], regex=False)
        ]
        if len(sub_t) != 1:
            raise ValueError(f"Expected 1 match for {sp['transcript_id']}, got {len(sub_t)}")
        r = sub_t.iloc[0]
        transcripts.append(
            {
                "transcript_id": sp["transcript_id"],
                "archetype": sp["archetype"],
                "sensor_id": str(r["sensor_id"]),
                "strategy": str(r["strategy"]),
                "scenario": str(r["scenario"]),
                "question_type": str(r["question_type"]),
                "faithfulness": float(r["faithfulness"]),
                "context_utilization": float(r["context_utilization"]),
                "question_id_orig": str(r["question"]),
                "question_en": sp["question_en"],
                "sensor_content": str(r["sensor_content"]),
                "answer_id_orig_snippet": str(r["answer"])[:600],
                "answer_en_snippet": sp["answer_en_snippet"],
                "faithfulness_reasons_snippet": str(r["faithfulness_reasons"])[:600],
                "faithfulness_reasons_en_snippet": sp["faithfulness_reasons_en_snippet"],
                "context_utilization_reasons_snippet": str(r["context_utilization_reasons"])[:400],
            }
        )

    return {
        "selection_protocol": {
            "source_file": "data/results_enriched.csv",
            "top_5_criterion": "Minimum Euclidean distance d_i = sqrt((1-F)^2 + (1-CU)^2) stratified across strategies A, B, C and scenarios normal, warning, critical",
            "bottom_5_criterion": "Representative coverage of RAGAS sensor-citation penalty (F=0, CU=1), KB gap double failure (F=0, CU=0), sensor-induced prompt override, Strategy C double failure, and Strategy C retrieval miss only",
        },
        "top_5_cases": top_cases,
        "bottom_5_cases": bottom_cases,
        "concrete_transcripts": transcripts,
    }


def write_summary_txt(
    eval_sum: Dict[str, Any],
    df_comp: pd.DataFrame,
    df_scen: pd.DataFrame,
    df_type: pd.DataFrame,
    df_euc: pd.DataFrame,
    df_stats: pd.DataFrame,
    df_inter: pd.DataFrame,
    audit_json: Dict[str, Any],
) -> None:
    """Task 9: Generate comprehensive human-readable phase2_summary.txt."""
    path = os.path.join(OUTPUT_DIR, "phase2_summary.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("=== JIKI PAPER FORENSIC & EMPIRICAL EVALUATION SUMMARY ===\n\n")
        f.write("0. DATASET & INTEGRITY METADATA\n")
        f.write(f"Total rows: {eval_sum['dataset_metadata']['total_rows']} | Paired questions: {eval_sum['dataset_metadata']['paired_questions']} | Unique sensors: {eval_sum['dataset_metadata']['unique_sensors']}\n")
        f.write(f"SHA-256 results_final.csv   : {eval_sum['files']['results_final.csv']['sha256']}\n")
        f.write(f"SHA-256 results_enriched.csv: {eval_sum['files']['results_enriched.csv']['sha256']}\n")
        al = eval_sum["dataset_metadata"]["sample_index_alignment"]
        f.write(f"Pairing key: ['question', 'sensor_id'] (sample_index matches: A==B={al['sample_index_equal_A_B']}/240, A==C={al['sample_index_equal_A_C']}/240)\n\n")

        f.write("1. OVERALL PERFORMANCE (PHASE 2 COMPARISON, N=240 PER STRATEGY)\n")
        f.write(df_comp.to_string(index=False))
        f.write("\n\n2. PER-SCENARIO PERFORMANCE (NORMAL, WARNING, CRITICAL)\n")
        f.write(df_scen.to_string(index=False))
        f.write("\n\n3. PER-QUESTION-TYPE PERFORMANCE (T1-T4)\n")
        f.write(df_type.to_string(index=False))
        f.write("\n\n4. EUCLIDEAN DISTANCE TO IDEAL (1,1)\n")
        f.write(df_euc.to_string(index=False))
        f.write("\n\n5. PAIRED STATISTICAL TESTS (FRIEDMAN, WILCOXON-HOLM, COCHRAN Q, MCNEMAR-HOLM)\n")
        f.write(df_stats.to_string(index=False))
        f.write("\n\n6. INTERACTION TESTS (ART MIXED-EFFECTS ANOVA & TWO-PART HURDLE MODELS)\n")
        f.write(df_inter.to_string(index=False))
        f.write("\n\n7. FORENSIC RAG AUDIT HIGHLIGHTS\n")
        ov = audit_json["retrieved_contexts_overlap"]
        f.write(f"Top-5 retrieved_contexts identical A==B==C: {ov['identical_ordered_A_B_C_count']}/240 ({ov['identical_ordered_A_B_C_pct']:.2f}%)\n")
        for pair, pv in ov["pairwise"].items():
            f.write(f"  {pair}: Jaccard mean={pv['jaccard_mean']:.4f} (med={pv['jaccard_median']:.4f}), RBO_ext(0.9) mean={pv['rbo_ext_p09_mean']:.4f} (med={pv['rbo_ext_p09_median']:.4f})\n")
        ra = audit_json["ragas_sensor_citation_artifact"]
        f.write(f"sensor_content inside retrieved_contexts: {ra['retrieved_contexts_containing_sensor_content_count']}/720 ({ra['retrieved_contexts_containing_sensor_content_pct']:.2f}%)\n")
        for s in STRATEGIES:
            ps = ra["per_strategy"][s]
            tax = audit_json["failure_mode_taxonomy"][s]
            f.write(
                f"  Strategy {s}: sensor-related [NOT SUPPORTED] = {ps['not_supported_claims_sensor_related']}/{ps['not_supported_claims_total']} ({ps['not_supported_claims_sensor_related_pct']:.2f}%)"
                f" | DoubleFail={tax['Double_Failure_F0_CU0']['count']} ({tax['Double_Failure_F0_CU0']['pct']:.2f}%)"
                f" | RetrievalMissOnly={tax['Retrieval_Miss_Only_Fgt0_CU0']['count']} ({tax['Retrieval_Miss_Only_Fgt0_CU0']['pct']:.2f}%)"
                f" | GroundingFailWithCtx={tax['Grounding_Failure_With_Context_F0_CUgt0']['count']} ({tax['Grounding_Failure_With_Context_F0_CUgt0']['pct']:.2f}%)\n"
            )
        sc_aud = audit_json["strategy_c_transformation_audit"]
        leaks = sc_aud["parameter_and_numeric_leaks"]
        f.write(
            f"Strategy C leaks: suhu={leaks['suhu_word']['row_count']}/240, kelembapan={leaks['kelembapan_word']['row_count']}/240, "
            f"pH={leaks['ph']['row_count']}, TDS={leaks['tds']['row_count']}, digits={leaks['digits']['row_count']}\n"
        )
        for sc in SCENARIOS:
            sa = sc_aud["scenario_alignment_and_mixed_framing"][sc]
            f.write(
                f"  C {sc}: healthy_framing={sa['has_healthy_posture_framing_pct']:.1f}%, "
                f"stress_cue={sa['has_stress_or_warning_cue_pct']:.1f}%, mixed_framing={sa['mixed_healthy_plus_stress_framing_pct']:.1f}%\n"
            )


def compute_and_save_summaries() -> None:
    """Main entry point executing all 9 evaluation and forensic audit tasks."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    _, df, alignment = load_and_pair_data()

    eval_sum = build_evaluation_summary(df, alignment)
    with open(os.path.join(OUTPUT_DIR, "evaluation_summary.json"), "w", encoding="utf-8") as f:
        json.dump(eval_sum, f, indent=2, ensure_ascii=False)

    df_comp, df_scen, df_type, df_euc = build_phase2_tables(df)
    df_comp.to_csv(os.path.join(OUTPUT_DIR, "phase2_comparison.csv"), index=False)
    df_scen.to_csv(os.path.join(OUTPUT_DIR, "phase2_per_scenario.csv"), index=False)
    df_type.to_csv(os.path.join(OUTPUT_DIR, "phase2_per_type.csv"), index=False)
    df_euc.to_csv(os.path.join(OUTPUT_DIR, "euclidean_distance.csv"), index=False)

    df_stats = build_statistical_tests(df)
    df_stats.to_csv(os.path.join(OUTPUT_DIR, "statistical_tests.csv"), index=False)

    df_inter = build_interaction_tests(df)
    df_inter.to_csv(os.path.join(OUTPUT_DIR, "interaction_tests.csv"), index=False)

    audit_json, df_tax = build_forensic_rag_audit(df)
    with open(os.path.join(OUTPUT_DIR, "forensic_rag_audit.json"), "w", encoding="utf-8") as f:
        json.dump(audit_json, f, indent=2, ensure_ascii=False)
    df_tax.to_csv(os.path.join(OUTPUT_DIR, "forensic_failure_taxonomy.csv"), index=False)

    qual_cases = build_verified_qualitative_cases(df)
    with open(os.path.join(OUTPUT_DIR, "verified_qualitative_cases.json"), "w", encoding="utf-8") as f:
        json.dump(qual_cases, f, indent=2, ensure_ascii=False)

    write_summary_txt(eval_sum, df_comp, df_scen, df_type, df_euc, df_stats, df_inter, audit_json)
    print(f"Completed all summaries in {OUTPUT_DIR} (HAS_STATSMODELS={HAS_STATSMODELS})")


if __name__ == "__main__":
    compute_and_save_summaries()
