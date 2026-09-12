import os
import pandas as pd
import numpy as np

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
    for s in strategies:
        for qt in qtypes:
            sub = df[(df['strategy'] == s) & (df['query_type'] == qt)] if 'query_type' in df.columns else df[(df['strategy'] == s)]
            if len(sub) > 0:
                records_t4.append({
                    'Strategy': strat_names[s],
                    'Query_Type': qt,
                    'Faithfulness_Median': sub['faithfulness'].median(),
                    'CU_Median': sub['context_utilization'].median(),
                    'N': len(sub)
                })
    if records_t4:
        df_t4 = pd.DataFrame(records_t4)
        t4_path = os.path.join(OUTPUT_DIR, "phase2_per_type.csv")
        df_t4.to_csv(t4_path, index=False)
        print(f"Saved Table 4 summary -> {t4_path}")

    # 4. Human-readable summary
    summary_txt = os.path.join(OUTPUT_DIR, "phase2_summary.txt")
    with open(summary_txt, "w") as f_out:
        f_out.write("=== JIKI PAPER EMPIRICAL EVALUATION SUMMARY ===\n\n")
        f_out.write("1. TABLE 2: OVERALL PERFORMANCE (720 RESPONSES)\n")
        f_out.write(df_t2.to_string(index=False))
        f_out.write("\n\n2. TABLE 3: PERFORMANCE ACROSS SENSOR OPERATIONAL SCENARIOS\n")
        f_out.write(df_t3.to_string(index=False))
        if records_t4:
            f_out.write("\n\n3. TABLE 4: PERFORMANCE ACROSS QUERY TAXONOMY (T1-T4)\n")
            f_out.write(df_t4.to_string(index=False))
        f_out.write("\n")
    print(f"Saved textual summary -> {summary_txt}")

if __name__ == "__main__":
    compute_and_save_summaries()
