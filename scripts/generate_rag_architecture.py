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
    "font.serif": ["Times New Roman", "STIX Two Text", "DejaVu Serif"],
    "mathtext.fontset": "stix",
})


def draw_rag_architecture():
    # Two-column figure* proportions (~7.0 in wide in PDF -> scale ~0.593;
    # 12.4 pt title -> ~7.4 pt PDF, 11.2 pt body -> ~6.7 pt PDF, 10.5 pt edge -> ~6.2 pt PDF)
    fig_w, fig_h = 11.80, 5.75
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, fig_h)
    ax.axis('off')

    # Soft academic palette
    palette = {
        "blue":   ("#eef5fb", "#1b4f7a"),
        "teal":   ("#eaf6f4", "#156358"),
        "green":  ("#eef7ee", "#216129"),
        "amber":  ("#fff7eb", "#a85400"),
        "rose":   ("#fdf0f0", "#9e2323"),
        "slate":  ("#f2f4f7", "#3a4757"),
    }

    def draw_block(x, y, w, h, title, lines, theme, title_lines=1):
        bg, fg = palette[theme]
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor=bg, edgecolor=fg, linewidth=1.35, zorder=2
        )
        ax.add_patch(rect)

        header_h = 0.40 if title_lines == 1 else 0.56
        ax.plot(
            [x + 0.10, x + w - 0.10],
            [y + h - header_h, y + h - header_h],
            color=fg, alpha=0.25, linewidth=0.9, zorder=3
        )
        ax.text(
            x + w / 2, y + h - header_h / 2, title,
            fontsize=12.4, fontweight='bold', ha='center', va='center',
            color=fg, linespacing=1.12, zorder=4
        )

        body_top = y + h - header_h
        body_center_y = (y + body_top) / 2
        ax.text(
            x + w / 2, body_center_y, "\n".join(lines),
            fontsize=11.2, ha='center', va='center',
            color='#1f2328', linespacing=1.32, zorder=4
        )

    def draw_arrow(x1, y1, x2, y2, color='#333333', lw=1.45, ls='-'):
        ax.annotate(
            '', xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.55,head_width=0.30",
                color=color, lw=lw, linestyle=ls,
                shrinkA=0, shrinkB=0
            ),
            zorder=5
        )

    def draw_ortho_arrow(pts, color='#333333', lw=1.45, ls='-'):
        xs = [p[0] for p in pts[:-1]]
        ys = [p[1] for p in pts[:-1]]
        ax.plot(xs, ys, color=color, lw=lw, linestyle=ls, solid_capstyle='round', zorder=5)
        x1, y1 = pts[-2]
        x2, y2 = pts[-1]
        draw_arrow(x1, y1, x2, y2, color=color, lw=lw, ls=ls)

    def draw_edge_label(x, y, text, color='#222222', ha='center', va='bottom', fontsize=9.6):
        ax.text(
            x, y, text, fontsize=fontsize, color=color,
            ha=ha, va=va, linespacing=1.15, zorder=6,
            bbox=dict(boxstyle='square,pad=0.04', facecolor='white', edgecolor='none', alpha=0.90)
        )

    # --- Block 1: System Inputs ---
    draw_block(
        0.10, 3.74, 2.25, 1.85,
        "1. System Inputs",
        [
            "User Query (T1–T4, ID)",
            "IoT Telemetry (5 params):",
            "pH, TDS, Water Temp,",
            "Air Temp, Humidity",
        ],
        "blue"
    )

    # --- Block 3: Static Knowledge Base (NO arrow from Block 1) ---
    draw_block(
        0.10, 0.45, 2.25, 1.70,
        "3. Static Knowledge\nBase",
        [
            "75 Curated Docs",
            "(4,217 Chunks in Qdrant)",
            "Dense + BM25 Index",
        ],
        "slate",
        title_lines=2
    )

    # --- Block 2: Telemetry Module ---
    draw_block(
        3.20, 3.74, 2.75, 1.85,
        "2. Telemetry Module",
        [
            "Strategy A: Raw Numerical",
            "Strategy B: Rule-Based Tags",
            "Strategy C: NL",
            "(Gemma-4:31b, temp=0)",
            "Output → Sensor Block",
        ],
        "green"
    )

    # --- Query Assembly Pill ---
    qa_x, qa_y, qa_w, qa_h = 3.20, 2.61, 2.75, 0.64
    qa_bg, qa_fg = palette["teal"]
    qa_rect = patches.FancyBboxPatch(
        (qa_x, qa_y), qa_w, qa_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=qa_bg, edgecolor=qa_fg, linewidth=1.25, zorder=2
    )
    ax.add_patch(qa_rect)
    ax.text(
        qa_x + qa_w / 2, qa_y + qa_h - 0.14,
        "Query Assembly",
        fontsize=10.8, fontweight='bold', ha='center', va='center',
        color=qa_fg, zorder=4
    )
    ax.text(
        qa_x + qa_w / 2, qa_y + 0.22,
        "Combined Query\n(Telemetry + User Query)",
        fontsize=10.2, ha='center', va='center',
        color='#1f2328', linespacing=1.18, zorder=4
    )

    # --- Block 4: Hybrid Retriever ---
    draw_block(
        3.20, 0.45, 2.75, 1.70,
        "4. Hybrid Retriever",
        [
            "BM25Okapi + Nomic Embed v2",
            "(768-d) + RRF (k=60)",
            "Region Cascade + MiniLM",
            "Reranker (top-10 → 5)",
        ],
        "blue"
    )

    # --- Block 5: LLM Generator ---
    draw_block(
        6.95, 1.55, 1.95, 2.75,
        "5. LLM Generator",
        [
            "Prompt Assembly:",
            "Sensor Block + Query",
            "+ Top-5 Chunks",
            "",
            "Model:",
            "Gemma-4:31b",
            "(Ollama Cloud,",
            "temp=0.1)",
        ],
        "amber"
    )

    # --- Block 6: RAGAS v0.4.3 Judge ---
    j_x, j_y, j_w, j_h = 9.65, 0.45, 2.05, 4.68
    j_bg, j_fg = palette["rose"]
    j_rect = patches.FancyBboxPatch(
        (j_x, j_y), j_w, j_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=j_bg, edgecolor=j_fg, linewidth=1.35, zorder=2
    )
    ax.add_patch(j_rect)
    j_header_h = 0.56
    ax.plot(
        [j_x + 0.10, j_x + j_w - 0.10],
        [j_y + j_h - j_header_h, j_y + j_h - j_header_h],
        color=j_fg, alpha=0.25, linewidth=0.9, zorder=3
    )
    ax.text(
        j_x + j_w / 2, j_y + j_h - j_header_h / 2,
        "6. RAGAS v0.4.3\nJudge",
        fontsize=12.4, fontweight='bold', ha='center', va='center',
        color=j_fg, linespacing=1.12, zorder=4
    )
    ax.text(
        j_x + j_w / 2, j_y + 2.98,
        "Judge Model:\ngpt-oss:120b\n(Ollama Cloud,\ntemp=0.0)\n\nMetrics:\n• Faithfulness\n• Context Utilization",
        fontsize=11.0, ha='center', va='center',
        color='#1f2328', linespacing=1.28, zorder=4
    )

    # Explicit evaluation scope callout inside Block 6
    note_rect = patches.FancyBboxPatch(
        (j_x + 0.10, j_y + 0.16), j_w - 0.20, 1.08,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        facecolor='#ffffff', edgecolor=j_fg, linewidth=1.05, linestyle='--', zorder=3
    )
    ax.add_patch(note_rect)
    ax.text(
        j_x + j_w / 2, j_y + 0.70,
        "Evaluated on\nRetrieved Chunks\nOnly (Sensor Block\nExcluded)",
        fontsize=10.3, fontweight='bold', ha='center', va='center',
        color=j_fg, linespacing=1.18, zorder=4
    )

    # --- Arrows ---
    # 1 -> 2 (IoT Telemetry)
    draw_arrow(2.35, 4.64, 3.20, 4.64, color=palette["blue"][1])
    draw_edge_label(2.775, 4.72, "IoT\nTelemetry", color=palette["blue"][1])

    # 1 -> Query Assembly (User Query)
    draw_ortho_arrow(
        [(1.50, 3.74), (1.50, 2.93), (3.20, 2.93)],
        color=palette["blue"][1]
    )
    draw_edge_label(2.35, 3.01, "User Query", color=palette["blue"][1])

    # 2 -> Query Assembly (Sensor Block)
    draw_arrow(4.575, 3.74, 4.575, 3.25, color=palette["green"][1])
    draw_edge_label(4.65, 3.495, "Sensor Block", color=palette["green"][1], ha='left', va='center')

    # Query Assembly -> 4 (Combined Query)
    draw_arrow(4.575, 2.61, 4.575, 2.15, color=palette["teal"][1])
    draw_edge_label(4.65, 2.38, "Combined Query", color=palette["teal"][1], ha='left', va='center')

    # 3 -> 4 (Static KB -> Hybrid Retriever)
    draw_arrow(2.35, 1.30, 3.20, 1.30, color=palette["slate"][1])
    draw_edge_label(2.775, 1.38, "4,217\nChunks", color=palette["slate"][1])

    # Query Assembly -> 5 (Sensor Block + Query)
    draw_arrow(5.95, 2.93, 6.95, 2.93, color=palette["teal"][1])
    draw_edge_label(6.45, 3.01, "Sensor Block\n+ Query", color=palette["teal"][1])

    # 4 -> 5 (Top-5 Chunks)
    draw_arrow(5.95, 1.84, 6.95, 1.84, color=palette["blue"][1])
    draw_edge_label(6.45, 1.92, "Top-5\nChunks", color=palette["blue"][1])

    # 5 -> 6 (Answer + Query)
    draw_arrow(8.90, 2.93, 9.65, 2.93, color=palette["amber"][1])
    draw_edge_label(9.275, 3.01, "Answer\n+ Query", color=palette["amber"][1])

    # 4 -> 6 (Retrieved Chunks Only, Sensor Block Excluded)
    draw_arrow(5.95, 0.82, 9.65, 0.82, color=palette["rose"][1], ls='--')
    draw_edge_label(
        7.80, 0.90,
        "Retrieved Chunks Only\n(Sensor Block Excluded)",
        color=palette["rose"][1]
    )

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    img_path = os.path.join(OUTPUT_DIR, 'rag_architecture.png')
    plt.savefig(img_path, dpi=DPI, bbox_inches='tight', pad_inches=0.05, facecolor='white')
    plt.close()
    print("RAG Architecture diagram saved to:", img_path)


if __name__ == "__main__":
    draw_rag_architecture()
