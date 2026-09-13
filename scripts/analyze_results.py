import os
import pandas as pd
import numpy as np
from scipy import stats

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_CSV = os.path.join(BASE_DIR, "data", "results_final.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "summaries")

def compute_and_save_summaries():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        return

    df = pd.read_csv(INPUT_CSV)
    print(f"Loaded {len(df)} evaluation records from {INPUT_CSV}")

    strategies = ['A', 'B', 'C']
    strat_names = {
        'A': 'Strategy A (Raw)',
        'B': 'Strategy B (Rule-Based)',
        'C': 'Strategy C (Natural Language)'
    }

    # 1. Overall Performance (Table 2 in Paper)
    records_t2 = []
    for s in strategies:
        sub = df[df['strategy'] == s]
        f = sub['faithfulness']
        cu = sub['context_utilization']
        records_t2.append({
            'Strategy': strat_names[s],
            'Faithfulness_Median': f.median(),
            'Faithfulness_Failure_Rate_Pct': (f == 0).mean() * 100,
            'CU_Median': cu.median(),
            'CU_Failure_Rate_Pct': (cu == 0).mean() * 100,
            'N': len(sub)
        })
    df_t2 = pd.DataFrame(records_t2)
    t2_path = os.path.join(OUTPUT_DIR, "phase2_comparison.csv")
    df_t2.to_csv(t2_path, index=False)
    print(f"Saved Table 2 summary -> {t2_path}")

    # 2. Per-Scenario Performance (Table 3 in Paper)
    scenarios = ['normal', 'warning', 'critical']
    records_t3 = []
    for s in strategies:
        for scen in scenarios:
            sub = df[(df['strategy'] == s) & (df['scenario'] == scen)]
            records_t3.append({
                'Strategy': strat_names[s],
                'Scenario': scen,
                'Faithfulness_Median': sub['faithfulness'].median(),
                'CU_Median': sub['context_utilization'].median(),
                'N': len(sub)
            })
    df_t3 = pd.DataFrame(records_t3)
    t3_path = os.path.join(OUTPUT_DIR, "phase2_per_scenario.csv")
    df_t3.to_csv(t3_path, index=False)
    print(f"Saved Table 3 summary -> {t3_path}")

    # 3. Per-Query-Type Breakdown (Table 4 in Paper)
    records_t4 = []
    qtypes = ['T1', 'T2', 'T3', 'T4']
    col_qtype = 'question_type' if 'question_type' in df.columns else 'query_type'
    for s in strategies:
        for qt in qtypes:
            sub = df[(df['strategy'] == s) & (df[col_qtype] == qt)]
            if len(sub) > 0:
                f = sub['faithfulness']
                cu = sub['context_utilization']
                records_t4.append({
                    'Strategy': strat_names[s],
                    'Query_Type': qt,
                    'Faithfulness_Median': f.median(),
                    'Faithfulness_Failure_Rate_Pct': (f == 0).mean() * 100,
                    'CU_Median': cu.median(),
                    'CU_Failure_Rate_Pct': (cu == 0).mean() * 100,
                    'N': len(sub)
                })
    df_t4 = pd.DataFrame(records_t4)
    t4_path = os.path.join(OUTPUT_DIR, "phase2_per_type.csv")
    df_t4.to_csv(t4_path, index=False)
    print(f"Saved Table 4 summary -> {t4_path}")

    # 4. Statistical Significance Tests (Kruskal-Wallis & Mann-Whitney U)
    stat_records = []
    pairs = [('A', 'B'), ('A', 'C'), ('B', 'C')]
    n_total = len(df)
    k_groups = len(strategies)

    for metric in ['faithfulness', 'context_utilization']:
        g_a = df[df['strategy'] == 'A'][metric]
        g_b = df[df['strategy'] == 'B'][metric]
        g_c = df[df['strategy'] == 'C'][metric]

        h_stat, p_kw = stats.kruskal(g_a, g_b, g_c)
        eps2 = (h_stat - k_groups + 1) / (n_total - k_groups)
        stat_records.append({
            'Test': 'Kruskal-Wallis',
            'Metric': metric,
            'Comparison': 'A vs B vs C',
            'Statistic_Name': 'H',
            'Statistic_Value': round(h_stat, 4),
            'p_value': p_kw,
            'p_bonferroni': p_kw,
            'Effect_Size_Name': 'epsilon_squared',
            'Effect_Size_Value': round(eps2, 4)
        })

        for s1, s2 in pairs:
            v1 = df[df['strategy'] == s1][metric]
            v2 = df[df['strategy'] == s2][metric]
            u_stat, p_mw = stats.mannwhitneyu(v1, v2, alternative='two-sided')
            n1, n2 = len(v1), len(v2)
            r_rb = 1 - (2 * u_stat) / (n1 * n2)
            p_bonf = min(p_mw * len(pairs), 1.0)
            stat_records.append({
                'Test': 'Mann-Whitney U',
                'Metric': metric,
                'Comparison': f'{s1} vs {s2}',
                'Statistic_Name': 'U',
                'Statistic_Value': round(u_stat, 4),
                'p_value': p_mw,
                'p_bonferroni': p_bonf,
                'Effect_Size_Name': 'rank_biserial_r',
                'Effect_Size_Value': round(r_rb, 4)
            })

    df_stats = pd.DataFrame(stat_records)
    stats_path = os.path.join(OUTPUT_DIR, "statistical_tests.csv")
    df_stats.to_csv(stats_path, index=False)
    print(f"Saved Statistical Tests -> {stats_path}")

    # 5. Human-readable summary
    summary_txt = os.path.join(OUTPUT_DIR, "phase2_summary.txt")
    with open(summary_txt, "w") as f_out:
        f_out.write("=== JIKI PAPER EMPIRICAL EVALUATION SUMMARY ===\n\n")
        f_out.write("1. TABLE 2: OVERALL PERFORMANCE (720 RESPONSES)\n")
        f_out.write(df_t2.to_string(index=False))
        f_out.write("\n\n2. TABLE 3: PERFORMANCE ACROSS SENSOR OPERATIONAL SCENARIOS\n")
        f_out.write(df_t3.to_string(index=False))
        f_out.write("\n\n3. TABLE 4: PERFORMANCE ACROSS QUERY TAXONOMY (T1-T4)\n")
        f_out.write(df_t4.to_string(index=False))
        f_out.write("\n\n4. STATISTICAL SIGNIFICANCE TESTS & EFFECT SIZES\n")
        f_out.write(df_stats.to_string(index=False))
        f_out.write("\n")
    print(f"Saved textual summary -> {summary_txt}")

if __name__ == "__main__":
    compute_and_save_summaries()
