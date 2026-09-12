import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "manuscript", "pics")
DPI = 300

plt.rcParams.update({
    "font.family": "serif",
})

def draw_perfect_rag_architecture():
    # Perfectly proportioned figure space: 6.8 x 2.4 inches
    fig, ax = plt.subplots(figsize=(6.8, 2.4))
    ax.set_xlim(0, 6.8)
    ax.set_ylim(0, 2.4)
    ax.axis('off')

    # Subtle academic colors
    c_blue = '#ebf3f9'
    c_green = '#edf7ed'
    c_orange = '#fff5ea'
    c_red = '#fdeeee'

    b_blue = '#1f77b4'
    b_green = '#2ca02c'
    b_orange = '#ff7f0e'
    b_red = '#d62728'

    # Node drawer helper - Ample margins, no text overflow
    def draw_node(x, y, w, h, title, subtitle, bg_color, border_color):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.03",
            facecolor=bg_color, edgecolor=border_color, linewidth=1.1
        )
        ax.add_patch(rect)
        ax.text(x + w/2, y + h - 0.22, title, fontsize=8.5, fontweight='bold', 
                ha='center', va='top', color=border_color)
        if subtitle:
            ax.text(x + w/2, y + 0.20, subtitle, fontsize=7.2, 
                    ha='center', va='bottom', color='#333333')

    # Edge drawer with explicit gap from nodes
    def draw_edge(x1, y1, x2, y2, color='#444444', lw=1.1):
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", color=color, lw=lw, mutation_scale=9))

    # Node Positions (Width = 6.8, Height = 2.4)
    # Column 1 (x = 0.2 to 1.5)
    draw_node(0.20, 1.30, 1.35, 0.90, "1. System Inputs", "Query (T1-T4)\n+ Sensor Data", c_blue, b_blue)
    draw_node(0.20, 0.15, 1.35, 0.90, "3. Static KB", "NFT Documents\n(4,217 Chunks)", c_blue, b_blue)

    # Column 2 (x = 1.85 to 3.25)
    draw_node(1.85, 1.30, 1.40, 0.90, "2. Telemetry Module", "Strategies A, B, C\nRepresentation", c_green, b_green)
    draw_node(1.85, 0.15, 1.40, 0.90, "4. Hybrid Retriever", "Qdrant Vector DB\n+ Re-ranker", c_blue, b_blue)

    # Column 3 (x = 3.60 to 5.00)
    draw_node(3.60, 0.35, 1.40, 1.65, "5. LLM Generator", "Prompt Assembly\n(Context + Telemetry)\n\nGenerator:\nGemma-4:31b", c_orange, b_orange)

    # Column 4 (x = 5.35 to 6.60)
    draw_node(5.35, 0.35, 1.25, 1.65, "6. RAGAS Judge", "Evaluator Model:\ngpt-oss:120b\n\nMetrics:\nFaithfulness (F)\nContext Util. (CU)", c_red, b_red)

    # Connecting Edges (clean gaps between nodes)
    # 1 -> 2
    draw_edge(1.55, 1.75, 1.85, 1.75, color=b_blue)
    # 1 -> 3
    draw_edge(0.875, 1.30, 0.875, 1.05, color=b_blue)
    # 3 -> 4
    draw_edge(1.55, 0.60, 1.85, 0.60, color=b_blue)

    # 2 -> 5
    draw_edge(3.25, 1.75, 3.60, 1.40, color=b_green)
    # 4 -> 5
    draw_edge(3.25, 0.60, 3.60, 0.95, color=b_blue)

    # 5 -> 6
    draw_edge(5.00, 1.175, 5.35, 1.175, color=b_orange)

    plt.tight_layout(pad=0.05)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    img_path = os.path.join(OUTPUT_DIR, 'rag_architecture.png')
    plt.savefig(img_path, dpi=DPI, bbox_inches='tight', pad_inches=0.02)
    plt.close()
    print("Perfect RAG Architecture diagram saved to:", img_path)

if __name__ == "__main__":
    draw_perfect_rag_architecture()
