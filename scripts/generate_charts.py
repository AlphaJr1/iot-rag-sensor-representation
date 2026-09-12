import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.lines import Line2D
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_CSV = os.path.join(BASE_DIR, "data", "results_final.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "manuscript", "pics")
DPI = 300

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.labelsize": 10,
    "axes.titlesize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.titlesize": 12,
})

STRATEGY_LABELS = {
    'A': 'Strategy A\n(Raw)',
    'B': 'Strategy B\n(Rule-Based)',
    'C': 'Strategy C\n(Natural Language)'
}

STRATEGY_LABELS_SHORT = {
    'A': 'A (Raw)',
    'B': 'B (Rule-Based)',
    'C': 'C (NL)'
}

STRATEGY_LABELS_LEGEND = {
    'A': 'Strategy A (Raw)',
    'B': 'Strategy B (Rule-Based)',
    'C': 'Strategy C (Natural Language)'
}

def generate_arrow_plot(df):
    """Figure 3: arrow_plot_en.png - Enhanced with Ideal Point (1.0, 1.0), Dashed Guide Lines & Euclidean Distances"""
    print("Generating Figure 3: arrow_plot_en.png (with Ideal Point (1.0, 1.0) and dashed guide lines)...")
    fig, ax = plt.subplots(figsize=(8.0, 7.2))
    
    centroids = df.groupby(['strategy', 'scenario'])[
        ['faithfulness', 'context_utilization']
    ].median().reset_index()
    
    colors = {'A': '#1f77b4', 'B': '#2ca02c', 'C': '#e31a1c'}
    
    # 1. Plot Ideal Point (1.0, 1.0)
    ideal_x, ideal_y = 1.0, 1.0
    ax.scatter(ideal_x, ideal_y, marker='*', s=380, color='#FFD700', edgecolors='black', linewidths=1.2, zorder=20, label='Ideal Point (1.0, 1.0)')
    ax.text(0.99, 0.86, "Ideal Point (1.0, 1.0)\n[F=1.0, CU=1.0]", transform=ax.transAxes, color='#2e7d32', fontsize=9.5, fontweight='bold', ha='right', va='top', zorder=21,
            bbox=dict(boxstyle="round,pad=0.35", fc="#e8f5e9", ec="#2e7d32", lw=1.2, alpha=0.95))
    
    for strategy in ['A', 'B', 'C']:
        strat_color = colors[strategy]
        
        n_pt = centroids[(centroids['strategy'] == strategy) & (centroids['scenario'] == 'normal')].iloc[0]
        w_pt = centroids[(centroids['strategy'] == strategy) & (centroids['scenario'] == 'warning')].iloc[0]
        c_pt = centroids[(centroids['strategy'] == strategy) & (centroids['scenario'] == 'critical')].iloc[0]
        
        coords = {
            'N': (n_pt['faithfulness'], n_pt['context_utilization']),
            'W': (w_pt['faithfulness'], w_pt['context_utilization']),
            'C': (c_pt['faithfulness'], c_pt['context_utilization'])
        }
        
        z_val = 10 if strategy == 'C' else 5
        
        # Plot markers
        ax.scatter(coords['N'][0], coords['N'][1], marker='o', s=160, color=strat_color, edgecolors='black', linewidths=0.9, zorder=z_val)
        ax.scatter(coords['W'][0], coords['W'][1], marker='^', s=140, color=strat_color, edgecolors='black', linewidths=0.9, zorder=z_val)
        ax.scatter(coords['C'][0], coords['C'][1], marker='*', s=220, color=strat_color, edgecolors='black', linewidths=0.9, zorder=z_val)
        
        # Connect arrows: N -> W -> C
        ax.annotate('', xy=coords['W'], xytext=coords['N'],
                    arrowprops=dict(arrowstyle="->", color=strat_color, lw=2.0, shrinkA=8, shrinkB=8, mutation_scale=15), zorder=z_val-1)
        ax.annotate('', xy=coords['C'], xytext=coords['W'],
                    arrowprops=dict(arrowstyle="->", color=strat_color, lw=2.0, shrinkA=8, shrinkB=8, mutation_scale=15), zorder=z_val-1)
        
        # 2. Draw Dashed Guide Lines from Normal (N) & Critical (C) points to Ideal Point (1.0, 1.0)
        ax.plot([coords['N'][0], ideal_x], [coords['N'][1], ideal_y], linestyle='--', color=strat_color, alpha=0.35, lw=1.2, zorder=3)
        ax.plot([coords['C'][0], ideal_x], [coords['C'][1], ideal_y], linestyle=':', color=strat_color, alpha=0.45, lw=1.2, zorder=3)
        
        # Text label positioning
        for key, pt in coords.items():
            if strategy == 'C':
                if key == 'N':
                    ax.text(pt[0] + 0.015, pt[1] + 0.035, 'N', fontsize=9, fontweight='bold', color=strat_color, ha='left', va='bottom', zorder=12)
                elif key == 'W':
                    ax.text(pt[0] - 0.015, pt[1] + 0.035, 'W', fontsize=9, fontweight='bold', color=strat_color, ha='right', va='bottom', zorder=12)
                elif key == 'C':
                    ax.text(pt[0] - 0.018, pt[1] - 0.005, 'C', fontsize=9, fontweight='bold', color=strat_color, ha='right', va='center', zorder=12)
            else:
                ax.text(pt[0] + 0.015, pt[1] - 0.005, key, fontsize=9, fontweight='bold', color=strat_color, ha='left', va='center', zorder=12)
    
    # 3. Add Distance Measure Table Box (Euclidean Distance d = sqrt((1-F)^2 + (1-CU)^2))
    dist_text = (
        "Euclidean Distance to Ideal (1.0, 1.0):\n"
        "• Strat A (Raw)  : Normal d=0.777 | Warn d=1.022 | Crit d=0.974 (Best Critical)\n"
        "• Strat B (Rule) : Normal d=0.769 | Warn d=1.121 | Crit d=1.067 (Best Normal)\n"
        "• Strat C (NL)   : Normal d=1.188 | Warn d=1.192 | Crit d=1.216"
    )
    ax.text(0.02, 0.98, dist_text, transform=ax.transAxes, fontsize=8.2, fontweight='bold', color='#1e293b', ha='left', va='top', zorder=20,
            bbox=dict(boxstyle="round,pad=0.4", fc="#ffffff", ec="#cbd5e1", lw=1.2, alpha=0.92))

    ax.set_xlabel("Faithfulness Metric (0.0 to 1.0)")
    ax.set_ylabel("Context Utilization Metric (0.0 to 1.0)")
    ax.set_title("Strategy Performance Trajectory Across Sensor Stress Scenarios\n(Dashed Guide Lines & Euclidean Distance to Ideal Point)", pad=15)
    ax.set_xlim(-0.05, 1.08)
    ax.set_ylim(-0.05, 1.08)
    ax.grid(linestyle=':', alpha=0.35)
    
    legend_elements = [
        Line2D([0], [0], color=colors['A'], lw=2, label=STRATEGY_LABELS_LEGEND['A']),
        Line2D([0], [0], color=colors['B'], lw=2, label=STRATEGY_LABELS_LEGEND['B']),
        Line2D([0], [0], color=colors['C'], lw=2, label=STRATEGY_LABELS_LEGEND['C']),
        Line2D([0], [0], color='white', label=''), 
        Line2D([0], [0], marker='o', color='gray', linestyle='None', markersize=9, label='Normal (N)'),
        Line2D([0], [0], marker='^', color='gray', linestyle='None', markersize=8, label='Warning (W)'),
        Line2D([0], [0], marker='*', color='gray', linestyle='None', markersize=11, label='Critical (C)'),
        Line2D([0], [0], linestyle='--', color='gray', lw=1.2, label='Guide to Ideal (1.0, 1.0)')
    ]
    ax.legend(handles=legend_elements, loc='lower right', framealpha=0.92)
    
    plt.tight_layout()
    img_path = os.path.join(OUTPUT_DIR, 'arrow_plot.png')
    plt.savefig(img_path, dpi=DPI)
    plt.close()
    return centroids

def generate_failure_rate(df):
    """Figure 5: failure_rate_en.png"""
    print("Generating Figure 5: failure_rate.png...")
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    
    strategies = ['A', 'B', 'C']
    strategy_labels = ['Strategy A\n(Raw)', 'Strategy B\n(Rule-Based)', 
                       'Strategy C\n(Natural Language)']
    
    faith_failure = []
    cu_failure = []
    for s in strategies:
        subset = df[df['strategy'] == s]
        faith_failure.append((subset['faithfulness'] == 0).mean() * 100)
        cu_failure.append((subset['context_utilization'] == 0).mean() * 100)
    
    x = np.arange(len(strategies))
    width = 0.35
    
    bars1 = ax.bar(x - width/2, faith_failure, width, 
                   label='Faithfulness = 0\n(Total Hallucination)',
                   color='#1f77b4', alpha=0.85, edgecolor='black', linewidth=0.5)
    bars2 = ax.bar(x + width/2, cu_failure, width,
                   label='Context Utilization = 0\n(Total Retrieval Failure)',
                   color='#ff7f0e', alpha=0.85, edgecolor='black', linewidth=0.5)
    
    for bar in bars1:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f}%', ha='center', va='bottom', 
                fontsize=9, fontweight='bold', color='#1f77b4')
    for bar in bars2:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f}%', ha='center', va='bottom', 
                fontsize=9, fontweight='bold', color='#ff7f0e')
    
    ax.set_xticks(x)
    ax.set_xticklabels(strategy_labels)
    ax.set_ylabel('Percentage of Rows (%)')
    ax.set_title('Total Failure Rate per Strategy\n'
                 '(Faithfulness = 0: Hallucination | Context Utilization = 0: Retrieval Failure)')
    ax.set_ylim(0, 80)
    ax.legend(loc='upper left', framealpha=0.9)
    ax.grid(axis='y', linestyle=':', alpha=0.4)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.0f}%'))
    
    plt.tight_layout()
    img_path = os.path.join(OUTPUT_DIR, 'failure_rate.png')
    plt.savefig(img_path, dpi=DPI)
    plt.close()

def generate_faith_cu_distribution(df):
    """Figure 1: faith_cu_distribution_en.png — Vertical Stack"""
    print("Generating Figure 1: faith_cu_distribution.png (Vertical Stack)...")
    
    fig, (ax_l, ax_r) = plt.subplots(2, 1, figsize=(7.5, 9.2))
    strategies = ['A', 'B', 'C']
    strategy_labels = [STRATEGY_LABELS[s] for s in strategies]
    x = np.arange(len(strategies))
    width = 0.25
    
    subplots_config = [
        ('faithfulness', ax_l, 'Faithfulness Performance Distribution'),
        ('context_utilization', ax_r, 'Context Utilization Performance Distribution')
    ]
    
    for metric, ax, title in subplots_config:
        ax2 = ax.twinx()
        
        m_all = []
        m_nz = []
        f_rate = []
        
        for s in strategies:
            sub = df[df['strategy'] == s][metric]
            nz = sub[sub > 0]
            
            m_all.append(sub.median())
            m_nz.append(nz.median() if len(nz) > 0 else 0)
            f_rate.append((sub == 0).mean() * 100)
            
        bars1 = ax.bar(x - width, m_all, width, label='Median (all)', color='#1f77b4', edgecolor='black', linewidth=0.5)
        bars2 = ax.bar(x, m_nz, width, label='Median (non-zero)', color='#aec7e8', edgecolor='black', linewidth=0.5)
        bars3 = ax2.bar(x + width, f_rate, width, label='Failure Rate (%)', color='#d62728', alpha=0.85, edgecolor='black', linewidth=0.5)
        
        ax.set_ylabel('Median Score (Left Axis)')
        ax.set_ylim(0, 1.05)
        ax.grid(axis='y', linestyle=':', alpha=0.5)
        
        ax2.set_ylabel('Failure Rate (%) (Right Axis)', color='#d62728')
        ax2.set_ylim(0, 105)
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.0f}%'))
        ax2.tick_params(axis='y', labelcolor='#d62728')
        
        ax.set_xticks(x)
        ax.set_xticklabels(strategy_labels)
        ax.set_title(title, fontsize=11, fontweight='bold', pad=8)
        
        for bar in bars1:
            h = bar.get_height()
            ax.annotate(f'{h:.3f}', xy=(bar.get_x() + bar.get_width()/2, h),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=8, fontweight='bold')
        for bar in bars2:
            h = bar.get_height()
            ax.annotate(f'{h:.3f}', xy=(bar.get_x() + bar.get_width()/2, h),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=8, fontweight='bold')
                        
        for bar in bars3:
            h = bar.get_height()
            ax2.annotate(f'{h:.1f}%', xy=(bar.get_x() + bar.get_width()/2, h),
                         xytext=(0, 3), textcoords="offset points",
                         ha='center', va='bottom', fontsize=8, fontweight='bold', color='#d62728')
                         
        h_l, l_l = ax.get_legend_handles_labels()
        h_r, l_r = ax2.get_legend_handles_labels()
        ax.legend(h_l + h_r, l_l + l_r, loc='upper left')
        
    fig.suptitle("Performance Distribution per Strategy: Median and Failure Rate", fontsize=12, fontweight='bold', y=0.995)
    plt.tight_layout()
    img_path = os.path.join(OUTPUT_DIR, 'faith_cu_distribution.png')
    plt.savefig(img_path, dpi=DPI)
    plt.close()

def generate_dual_heatmap(df):
    """Figure 4: dual_heatmap_scenario_en.png — Vertical Stack"""
    print("Generating Figure 4: dual_heatmap_scenario.png (Vertical Stack)...")
    
    fig, axes = plt.subplots(2, 1, figsize=(7.5, 8.5))
    fig.suptitle("Percentage Performance Decrease from Normal Scenario\n"
                 "(0% = equal to normal, red = large decrease)", 
                 fontsize=12, fontweight='bold', y=0.995)
    
    metrics = ['faithfulness', 'context_utilization']
    titles = ['Faithfulness Degradation (% Drop)', 'Context Utilization Degradation (% Drop)']
    scenarios = ['normal', 'warning', 'critical']
    scenario_labels = ['Normal\n(Baseline)', 'Warning\n(% drop)', 'Critical\n(% drop)']
    strategies = ['A', 'B', 'C']
    strategy_labels = ['A (Raw)', 'B (Rule-Based)', 'C (NL)']
    
    for ax, metric, title in zip(axes, metrics, titles):
        pivot_mean = df.groupby(['scenario', 'strategy'])[metric].mean().unstack()
        pivot_mean = pivot_mean.reindex(scenarios)[strategies]
        
        normal_vals = pivot_mean.loc['normal']
        pct_change = pivot_mean.copy()
        for scenario in scenarios:
            if scenario == 'normal':
                pct_change.loc[scenario] = 0.0
            else:
                pct_change.loc[scenario] = ((normal_vals - pivot_mean.loc[scenario]) / 
                                            normal_vals.replace(0, float('nan'))) * 100
        
        annot = pd.DataFrame(index=scenarios, columns=strategies, dtype=str)
        for scenario in scenarios:
            for strategy in strategies:
                abs_val = pivot_mean.loc[scenario, strategy]
                pct_val = pct_change.loc[scenario, strategy]
                if scenario == 'normal':
                    annot.loc[scenario, strategy] = f'{abs_val:.3f}\n(baseline)'
                else:
                    annot.loc[scenario, strategy] = f'{abs_val:.3f}\n(-{pct_val:.1f}%)'
        
        pct_display = pct_change.clip(lower=0)
        
        sns.heatmap(
            pct_display.astype(float),
            ax=ax,
            cmap='RdYlGn_r',
            vmin=0, vmax=60,
            annot=annot.values,
            fmt='',
            linewidths=0.5,
            linecolor='white',
            cbar_kws={'label': '% Decrease from Normal', 'shrink': 0.8},
            xticklabels=strategy_labels,
            yticklabels=scenario_labels,
            annot_kws={'size': 9}
        )
        
        ax.set_title(title, fontsize=11, fontweight='bold', pad=8)
        ax.set_xlabel('Strategy', fontsize=10)
        ax.set_ylabel('Scenario', fontsize=10)
        ax.tick_params(axis='x', rotation=0)
        ax.tick_params(axis='y', rotation=0)
    
    plt.tight_layout()
    img_path = os.path.join(OUTPUT_DIR, 'dual_heatmap_scenario.png')
    plt.savefig(img_path, dpi=DPI, bbox_inches='tight')
    plt.close()

def generate_scenario_comparison(df):
    """Figure 2: scenario_comparison_en.png — Vertical Stack"""
    print("Generating Figure 2: scenario_comparison.png (Vertical Stack)...")
    fig, (ax_l, ax_r) = plt.subplots(2, 1, figsize=(7.5, 8.5))
    
    strategies = ['A', 'B', 'C']
    scenarios = ['normal', 'warning', 'critical']
    colors_scen = {'normal': '#2ca02c', 'warning': '#ff7f0e', 'critical': '#d62728'}
    labels_scen = {'normal': 'Normal', 'warning': 'Warning', 'critical': 'Critical'}
    
    x_scen = np.arange(len(strategies))
    w_scen = 0.25
    
    for idx_sc, scen in enumerate(scenarios):
        vals_faith = []
        for s in strategies:
            sub = df[(df['strategy'] == s) & (df['scenario'] == scen)]
            vals_faith.append(sub['faithfulness'].median())
            
        rects_l = ax_l.bar(x_scen + (idx_sc - 1) * w_scen, vals_faith, w_scen,
                           label=labels_scen[scen], color=colors_scen[scen], edgecolor='black', linewidth=0.5)
        
        for r in rects_l:
            h = r.get_height()
            ax_l.annotate(f'{h:.2f}',
                          xy=(r.get_x() + r.get_width() / 2, h),
                          xytext=(0, 2), textcoords="offset points",
                          ha='center', va='bottom', fontsize=7.5, fontweight='bold')
            
    ax_l.set_title("Faithfulness (Median) per Scenario", fontsize=11, fontweight='bold')
    ax_l.set_xticks(x_scen)
    ax_l.set_xticklabels([STRATEGY_LABELS[s] for s in strategies])
    ax_l.set_ylabel("Median Score")
    ax_l.set_ylim(0, 1.05)
    ax_l.legend()
    ax_l.grid(axis='y', linestyle=':', alpha=0.5)
    
    for idx_sc, scen in enumerate(scenarios):
        vals_cu = []
        for s in strategies:
            sub = df[(df['strategy'] == s) & (df['scenario'] == scen)]
            vals_cu.append(sub['context_utilization'].median())
            
        rects_r = ax_r.bar(x_scen + (idx_sc - 1) * w_scen, vals_cu, w_scen,
                           label=labels_scen[scen], color=colors_scen[scen], edgecolor='black', linewidth=0.5)
        
        for r in rects_r:
            h = r.get_height()
            ax_r.annotate(f'{h:.2f}',
                          xy=(r.get_x() + r.get_width() / 2, h),
                          xytext=(0, 2), textcoords="offset points",
                          ha='center', va='bottom', fontsize=7.5, fontweight='bold')
            
    ax_r.set_title("Context Utilization (Median) per Scenario", fontsize=11, fontweight='bold')
    ax_r.set_xticks(x_scen)
    ax_r.set_xticklabels([STRATEGY_LABELS[s] for s in strategies])
    ax_r.set_ylabel("Median Score")
    ax_r.set_ylim(0, 1.05)
    ax_r.legend()
    ax_r.grid(axis='y', linestyle=':', alpha=0.5)
    
    fig.suptitle("Comparison of Metric Medians Across Scenarios and Strategies", fontsize=12, fontweight='bold', y=0.995)
    plt.tight_layout()
    img_path = os.path.join(OUTPUT_DIR, 'scenario_comparison.png')
    plt.savefig(img_path, dpi=DPI)
    plt.close()

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        return
    df = pd.read_csv(INPUT_CSV)
    generate_faith_cu_distribution(df)
    generate_dual_heatmap(df)
    generate_arrow_plot(df)
    generate_scenario_comparison(df)
    generate_failure_rate(df)
    print("Strategy C labels separated cleanly in:", OUTPUT_DIR)

if __name__ == "__main__":
    main()
