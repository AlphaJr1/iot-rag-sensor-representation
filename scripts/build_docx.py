import os
import re
import docx
from docx.shared import Inches, Pt, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn


def set_cell_margins(cell, top=30, bottom=30, left=35, right=35):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for margin_name, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{margin_name}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')

    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:sz'), '6')
    top.set(qn('w:space'), '0')
    top.set(qn('w:color'), 'auto')
    tblBorders.append(top)

    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '0')
    bottom.set(qn('w:color'), 'auto')
    tblBorders.append(bottom)

    for side in ['left', 'right', 'insideV', 'insideH']:
        node = OxmlElement(f'w:{side}')
        node.set(qn('w:val'), 'none')
        tblBorders.append(node)

    tblPr.append(tblBorders)


def set_row_bottom_border(row):
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = OxmlElement('w:tcBorders')
        b = OxmlElement('w:bottom')
        b.set(qn('w:val'), 'single')
        b.set(qn('w:sz'), '4')
        b.set(qn('w:color'), 'auto')
        tcBorders.append(b)
        tcPr.append(tcBorders)


def set_table_col_widths(table, col_widths_mm):
    col_widths_dxa = [int(round(w * 56.6929)) for w in col_widths_mm]
    total_dxa = sum(col_widths_dxa)

    tblPr = table._tbl.tblPr
    for old_ind in tblPr.findall(qn('w:tblInd')):
        tblPr.remove(old_ind)
    for old_tblW in tblPr.findall(qn('w:tblW')):
        tblPr.remove(old_tblW)

    tblW = OxmlElement('w:tblW')
    tblW.set(qn('w:w'), str(total_dxa))
    tblW.set(qn('w:type'), 'dxa')
    tblPr.insert(0, tblW)

    old_grid = table._tbl.find(qn('w:tblGrid'))
    if old_grid is not None:
        table._tbl.remove(old_grid)
    new_grid = OxmlElement('w:tblGrid')
    for dxa in col_widths_dxa:
        gc = OxmlElement('w:gridCol')
        gc.set(qn('w:w'), str(dxa))
        new_grid.append(gc)
    tblPr_idx = list(table._tbl).index(tblPr)
    table._tbl.insert(tblPr_idx + 1, new_grid)

    table.autofit = False
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(r'<w:cantSplit %s/>' % nsdecls('w')))
        for c_idx, dxa in enumerate(col_widths_dxa):
            cell = row.cells[c_idx]
            cell.width = dxa
            tcPr = cell._tc.get_or_add_tcPr()
            for old_tcW in tcPr.findall(qn('w:tcW')):
                tcPr.remove(old_tcW)
            tcW = OxmlElement('w:tcW')
            tcW.set(qn('w:w'), str(dxa))
            tcW.set(qn('w:type'), 'dxa')
            tcPr.insert(0, tcW)


def format_run(run, font_name="Times New Roman", size_pt=10, bold=False, italic=False, sub=False, sup=False):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if sub:
        run.font.subscript = True
    if sup:
        run.font.superscript = True
    rPr = run._r.get_or_add_rPr()
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)
    rFonts.set(qn('w:cs'), font_name)
    rPr.append(rFonts)


def add_p(doc, text="", style='Normal', align=WD_ALIGN_PARAGRAPH.JUSTIFY,
          sp_b=0, sp_a=3, lsp=1.0, keep_with_next=False):
    p = doc.add_paragraph(text, style=style)
    p.alignment = align
    p.paragraph_format.space_before = Pt(sp_b)
    p.paragraph_format.space_after = Pt(sp_a)
    p.paragraph_format.line_spacing = lsp
    if keep_with_next:
        p.paragraph_format.keep_with_next = True
    return p


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_path = os.path.join(base_dir, "jiki_artifacts", "AuthorGuideline_JIKI.docx")
    output_path = os.path.join(base_dir, "manuscript", "draft.docx")

    doc = docx.Document(template_path)

    # Clear template Section 0 paragraphs (0 to 21)
    for i in range(22):
        p = doc.paragraphs[i]
        p.text = ""
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)

    # P1: Title
    p_title = doc.paragraphs[1]
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(4)
    p_title.paragraph_format.space_after = Pt(10)
    r = p_title.add_run("Evaluation of Sensor Representation Strategies in Retrieval-Augmented Generation Assistants for NFT Hydroponics")
    format_run(r, size_pt=18, bold=True)

    # P4: Double-Blind Anonymous Authors
    p_author = doc.paragraphs[4]
    p_author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_author.paragraph_format.space_before = Pt(0)
    p_author.paragraph_format.space_after = Pt(4)
    r = p_author.add_run("Anonymous Author(s)")
    format_run(r, size_pt=10, bold=True)
    r = p_author.add_run("1")
    format_run(r, size_pt=7.0, sup=True, bold=True)
    r = p_author.add_run(" (left blank for double-blind review)")
    format_run(r, size_pt=10, italic=True)

    # P6: Double-Blind Anonymous Affiliation
    p_aff = doc.paragraphs[6]
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(2)
    r = p_aff.add_run("1")
    format_run(r, size_pt=7.0, sup=True)
    r = p_aff.add_run(" Department, Faculty, University, City, Country (left blank for double-blind review)")
    format_run(r, size_pt=10, bold=False)

    # P8: Double-Blind Anonymous Email
    p_email = doc.paragraphs[8]
    p_email.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_email.paragraph_format.space_before = Pt(0)
    p_email.paragraph_format.space_after = Pt(10)
    r = p_email.add_run("E-mail: anonymous@institution.edu (left blank for double-blind review)")
    format_run(r, size_pt=10, italic=True)

    # P10: Abstract Heading (10 pt bold per JIKI Guideline)
    p_abs_h = doc.paragraphs[10]
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_h.paragraph_format.space_before = Pt(4)
    p_abs_h.paragraph_format.space_after = Pt(3)
    r = p_abs_h.add_run("Abstract")
    format_run(r, size_pt=10, bold=True)

    # P12: Abstract Content (10 pt single-spaced per JIKI Guideline)
    p_abs = doc.paragraphs[12]
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_before = Pt(0)
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.0
    abs_text = (
        "Retrieval-Augmented Generation (RAG) assistants for Nutrient Film Technique (NFT) hydroponics must integrate "
        "dynamic Internet of Things (IoT) telemetry with static agronomic literature. This study compares Strategy A "
        "(Raw key-value pairs), Strategy B (Rule-Based threshold tags), and Strategy C (Natural Language descriptions "
        "via an auxiliary LLM) over a 75-document knowledge base (4,217 chunks). "
        "Using a paired design across 240 Indonesian questions, 60 synthetic single-parameter deviation profiles (normal, warning, "
        "critical), and four query types (720 responses), we evaluate RAGAS v0.4.3 Faithfulness (groundedness against retrieved "
        "passages) and Context Utilization (rank-weighted retrieval-context precision). Paired Friedman "
        "and Wilcoxon-Holm tests confirm significant divergence (p < 0.001) and reveal three findings. "
        "First, telemetry formatting triggers a groundedness versus retrieval-drift trade-off: Strategy C attains the highest "
        "Faithfulness (median 0.342, 5.8% failure) but incurs retrieval drift (Context Utilization median "
        "0.000, 65.0% failure; top-5 Jaccard overlap with A of 0.005), whereas Strategy A achieves the highest Context "
        "Utilization (0.700, 13.8% failure) with the lowest Faithfulness (0.119, 26.7% failure). "
        "Second, RAGAS penalizes sensor-grounded answers when telemetry is excluded from evaluated contexts (54.4% of unsupported "
        "claims in A reference sensors); deterministic sensor-credit sensitivity bounds raise A's median Faithfulness to 0.689 "
        "(vs. 0.667 for B, 0.647 for C). Third, deterministic ground-truth checks on warning and critical cases (n = 166) show "
        "Strategy B leads joint parameter-and-direction detection (90.4% vs. 83.1% for A and 78.3% for C; p = 0.0018). "
        "These results motivate query-aware routing and sensor-inclusive evaluation."
    )
    r = p_abs.add_run(abs_text)
    format_run(r, size_pt=10, bold=False)

    # P14: Keywords
    p_kw = doc.paragraphs[14]
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.space_before = Pt(0)
    p_kw.paragraph_format.space_after = Pt(8)
    r1 = p_kw.add_run("Keywords: ")
    format_run(r1, size_pt=10, bold=True)
    r2 = p_kw.add_run("Context Utilization, Faithfulness, Large Language Models, NFT Hydroponics, Retrieval-Augmented Generation")
    format_run(r2, size_pt=10, italic=True)

    # Remove old template tables and trailing paragraphs
    while len(doc.tables) > 0:
        t = doc.tables[0]._tbl
        t.getparent().remove(t)
    while len(doc.paragraphs) > 23:
        p_last = doc.paragraphs[-1]
        p_last._p.getparent().remove(p_last._p)
    # Strip List Paragraph / numPr artifact from P22 while keeping its <w:sectPr>
    p_sect = doc.paragraphs[22]
    p_sect.text = ""
    p_sect.style = doc.styles["Normal"]
    p_sect.paragraph_format.space_before = Pt(0)
    p_sect.paragraph_format.space_after = Pt(0)
    if p_sect._p.pPr is not None:
        num_pr = p_sect._p.pPr.find(qn("w:numPr"))
        if num_pr is not None:
            p_sect._p.pPr.remove(num_pr)

    def add_h1(text):
        p = add_p(doc, align=WD_ALIGN_PARAGRAPH.LEFT, sp_b=9, sp_a=3.5, keep_with_next=True)
        r = p.add_run(text)
        format_run(r, size_pt=10, bold=True)
        return p

    def add_h2(text):
        p = add_p(doc, align=WD_ALIGN_PARAGRAPH.LEFT, sp_b=7, sp_a=2.5, keep_with_next=True)
        r = p.add_run(text)
        format_run(r, size_pt=10, bold=True, italic=True)
        return p

    def add_runs_with_species_italics(p, text, size_pt=10):
        parts = re.split(r'\b(Pythium|Brassica rapa)\b', text)
        for part in parts:
            if not part:
                continue
            r = p.add_run(part)
            format_run(r, size_pt=size_pt, italic=(part in ("Pythium", "Brassica rapa")))

    def add_body(text):
        last_p = None
        lines = text.split("\n")
        for idx, line in enumerate(lines):
            sp_after = 4.0 if idx == len(lines) - 1 else 2.5
            p = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=0, sp_a=sp_after, lsp=1.0)
            add_runs_with_species_italics(p, line, size_pt=10)
            last_p = p
        return last_p

    def add_mono(text):
        p = add_p(doc, align=WD_ALIGN_PARAGRAPH.LEFT, sp_b=1.5, sp_a=2.5, lsp=1.0)
        p.paragraph_format.left_indent = Inches(0.15)
        r = p.add_run(text)
        format_run(r, font_name="Courier New", size_pt=8)
        return p

    def set_section_cols(sec, num_cols):
        sec.page_width = Mm(210.0)
        sec.page_height = Mm(297.0)
        sec.top_margin = Mm(30.0)
        sec.bottom_margin = Mm(30.0)
        sec.left_margin = Mm(30.0)
        sec.right_margin = Mm(30.0)
        for old_cols in sec._sectPr.findall(qn('w:cols')):
            sec._sectPr.remove(old_cols)
        if num_cols == 2:
            c = parse_xml(f'<w:cols {nsdecls("w")} w:num="2" w:space="396"/>')
        else:
            c = parse_xml(f'<w:cols {nsdecls("w")} w:space="396"/>')
        sec._sectPr.append(c)

    def enter_full_width():
        sec = doc.add_section(WD_SECTION.CONTINUOUS)
        set_section_cols(sec, 1)

    def exit_full_width():
        sec = doc.add_section(WD_SECTION.CONTINUOUS)
        set_section_cols(sec, 2)

    def add_equation(runs_spec, eq_num, size_pt=9.0):
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tblPr = tbl._tbl.tblPr
        tblBorders = OxmlElement('w:tblBorders')
        for side in ['top', 'bottom', 'left', 'right', 'insideH', 'insideV']:
            node = OxmlElement(f'w:{side}')
            node.set(qn('w:val'), 'none')
            tblBorders.append(node)
        tblPr.append(tblBorders)
        set_table_col_widths(tbl, [61.5, 10.0])
        c0, c1 = tbl.rows[0].cells[0], tbl.rows[0].cells[1]
        set_cell_margins(c0, top=28, bottom=28, left=10, right=10)
        set_cell_margins(c1, top=28, bottom=28, left=10, right=10)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_before = Pt(2)
        p0.paragraph_format.space_after = Pt(2)
        for item in runs_spec:
            txt = item[0]
            it = item[1] if len(item) > 1 else True
            sub = item[2] if len(item) > 2 else False
            sup = item[3] if len(item) > 3 else False
            r = p0.add_run(txt)
            format_run(r, size_pt=size_pt, italic=it, sub=sub, sup=sup)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_before = Pt(2)
        p1.paragraph_format.space_after = Pt(2)
        r_num = p1.add_run(f"({eq_num})")
        format_run(r_num, size_pt=9.0, italic=False)
        add_p(doc, sp_a=2.5)

    def add_figure(img_path, caption, fig_width_mm=71.5, full_width=False):
        if full_width:
            enter_full_width()
            if fig_width_mm == 71.5:
                fig_width_mm = 144.0
        if not os.path.isabs(img_path):
            cand1 = os.path.join(base_dir, "manuscript", "pics", os.path.basename(img_path))
            cand2 = os.path.join(base_dir, img_path)
            if os.path.exists(cand1):
                img_path = cand1
            elif os.path.exists(cand2):
                img_path = cand2
        p_img = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=5, sp_a=2.0, keep_with_next=True)
        r_img = p_img.add_run()
        r_img.add_picture(img_path, width=Mm(fig_width_mm))

        p_cap = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=2.0, sp_a=5.5)
        r_cap = p_cap.add_run(caption)
        format_run(r_cap, size_pt=8)
        if full_width:
            exit_full_width()

    def add_styled_table(title, rows_data, col_widths_mm, center_cols=None, font_pt=7.5, note_text=None, hdr_rows=None, full_width=False):
        if full_width:
            enter_full_width()
        if center_cols is None:
            center_cols = set()
        if hdr_rows is None:
            hdr_rows = {0}
        p_t = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=6, sp_a=2.0, keep_with_next=True)
        r = p_t.add_run(title)
        format_run(r, size_pt=8, bold=True)

        tbl = doc.add_table(rows=len(rows_data), cols=len(col_widths_mm))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(tbl)
        set_table_col_widths(tbl, col_widths_mm)

        for r_idx, row_vals in enumerate(rows_data):
            row = tbl.rows[r_idx]
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement('w:cantSplit'))
            is_hdr = r_idx in hdr_rows
            if is_hdr:
                set_row_bottom_border(row)
            keep_next_row = (r_idx < len(rows_data) - 1) and (len(rows_data) <= 22)
            for c_idx, val in enumerate(row_vals):
                cell = row.cells[c_idx]
                cell.text = val
                set_cell_margins(cell, top=26 if full_width else 22, bottom=26 if full_width else 22, left=28 if full_width else 18, right=28 if full_width else 18)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in center_cols else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                if keep_next_row:
                    p.paragraph_format.keep_with_next = True
                format_run(p.runs[0], size_pt=font_pt, bold=is_hdr)

        if note_text:
            p_n = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=2.0, sp_a=4.5)
            r_n = p_n.add_run(note_text)
            format_run(r_n, size_pt=7.5 if full_width else 7.0, italic=True)
        else:
            add_p(doc, sp_a=4.5)
        if full_width:
            exit_full_width()

    # ================= 1. INTRODUCTION =================
    add_h1("1. Introduction")
    add_body(
        "Smart farming applications incorporating Internet of Things (IoT) sensors support real-time monitoring and environmental "
        "control in precision agriculture, particularly in Nutrient Film Technique (NFT) hydroponics [1, 2]. An NFT system circulates a thin "
        "film of nutrient solution across bare plant roots under tight environmental tolerances. Standard greenhouse agronomy "
        "references establish target operating ranges for leafy crops around pH 5.5-6.5, electrical conductivity / Total "
        "Dissolved Solids (TDS) of 800-1500 ppm, water temperature of 18-24°C, ambient air temperature of 20-30°C, and "
        "relative humidity of 50-70% [3, 4], consistent with Indonesian NFT monitoring deployments [5, 6, 1]. Sustained "
        "deviations from these boundaries induce nutrient lock, physiological wilting, or root-zone pathogen outbreaks such "
        "as Pythium root rot [4, 1]. An intelligent assistant that synthesizes live IoT telemetry with static agronomic "
        "literature can support growers during real-time monitoring and troubleshooting [7, 8, 9]."
    )
    add_body(
        "Large Language Models (LLMs) generate fluent domain dialogue but remain prone to hallucinations and lack real-time "
        "grounding [10]. Retrieval-Augmented Generation (RAG) mitigates ungrounded claims by retrieving relevant passages from "
        "an external knowledge base before answer generation [11, 12, 9]. In IoT-enabled hydroponics, however, a RAG assistant "
        "must jointly process two heterogeneous inputs: unstructured agronomic documents and dynamic numerical sensor streams "
        "[13, 14, 15]. Incorporating raw numerical telemetry directly into natural language prompts is error-prone because LLMs "
        "struggle to reason reliably over threshold bounds and surface number formatting [16, 17, 18]."
    )
    add_body(
        "This paper investigates how sensor telemetry representation affects both retrieval behavior and answer groundedness in "
        "an Indonesian NFT hydroponics RAG assistant. We evaluate three concrete injection strategies: Strategy A (Raw), which "
        "injects numerical key-value pairs; Strategy B (Rule-Based), which maps readings into discrete status labels using "
        "deterministic agronomic thresholds; and Strategy C (Natural Language), which uses an auxiliary LLM call to translate "
        "status labels into qualitative plant-room observations without parameter names or digits. Because the assembled query "
        "(sensor block plus user question) drives hybrid retrieval while the sensor block also conditions answer generation, "
        "telemetry formatting can shift both which chunks are retrieved and how the generator uses them. We evaluate all 720 "
        "paired responses (240 questions × 3 strategies) using RAGAS v0.4.3 Faithfulness and Context Utilization (CU) [19, 20, 21], "
        "complemented by a forensic audit of retrieval overlap, answer verbosity, transformation fidelity, and sensor-citation artifacts."
    )
    add_body(
        "The primary contributions of this work are threefold. First, we implement a sensor-conditioned Indonesian RAG pipeline "
        "for NFT hydroponics integrating dense-sparse Reciprocal Rank Fusion (RRF), region-cascade filtering, cross-encoder "
        "reranking, and three telemetry formatting modules. Second, we conduct a paired non-parametric evaluation across 240 "
        "questions covering three operational states (normal, warning, critical) and four query types (T1-T4), establishing a "
        "quantified groundedness versus retrieval-drift trade-off. Third, through forensic RAG auditing, we quantify four failure "
        "modes and demonstrate that standard reference-free RAGAS Faithfulness penalizes sensor-grounded answers "
        "when the injected sensor block is excluded from evaluated contexts."
    )

    # ================= 2. RELATED WORK =================
    add_h1("2. Related Work")
    add_h2("2.1. RAG in Precision Agriculture and IoT Reasoning")
    add_body(
        "Retrieval-Augmented Generation has become a standard architecture for grounding LLMs in specialized domains [11, 12, 22]. "
        "Recent agricultural systems combine RAG with domain-specific corpora to answer farming queries [7, 8, 13, 23]. AgriGPT [8] "
        "and AgriRegion [7] show that localized agronomic manuals reduce domain hallucinations, Crop GraphRAG [23] integrates "
        "knowledge graphs for pest and disease QA, and AgriHubi [13] evaluates Finnish horticultural QA via iterative human-centric "
        "user studies emphasizing preprocessing quality. However, these agricultural RAG systems operate exclusively over static "
        "text or graph corpora without live IoT sensor conditioning."
    )
    add_body(
        "Outside agriculture, IoT-LLM [14] preprocesses physical sensor signals and couples them with IoT-oriented RAG for "
        "physical-world reasoning, while Penetrative AI [24] demonstrates that LLMs can interpret both raw and processed IoT "
        "sensor patterns depending on task framing. To our knowledge, the present work is the first systematic comparison of "
        "three telemetry representation strategies, Strategy A (Raw), Strategy B (Rule-Based), and Strategy C (Natural Language), "
        "in RAG assistants for NFT hydroponics, benchmarking both operational stress regimes and RAGAS evaluation artifacts. "
        "Table 1 summarizes the comparative positioning against prior agricultural and IoT-LLM systems."
    )

    t1_gap = [
        ["Study / System", "Domain", "Modality", "Sensor Rep.", "Evaluation", "Failure Analysis"],
        ["AgriGPT [8]", "General Farming", "Static Manuals", "None", "QA Accuracy", "Not Addressed"],
        ["AgriRegion [7]", "Regional Agron.", "Localized Text", "None", "Expert Review", "Not Addressed"],
        ["Crop GraphRAG [23]", "Crop Pathology", "KG + Chunks", "None", "Graph Precision", "Partial (Graph)"],
        ["AgriHubi [13]", "Horticulture QA", "Preproc. Manuals", "None", "User Studies", "Not Addressed"],
        ["IoT-LLM [14]", "General IoT", "IoT + RAG", "Preprocessed", "Task Accuracy", "Preproc. Ablation"],
        ["Penetrative AI [24]", "Physical Sensing", "Raw/Proc. Signals", "Raw / Text", "Signal Tasks", "Not RAG-Cond."],
        ["Proposed Work", "NFT Hydroponics", "Text + IoT", "Raw, Rule, NL", "Paired RAGAS (720)", "Taxonomy + Audit"],
    ]
    add_styled_table(
        "Table 1. Comparative Gap Analysis of Agricultural and IoT-Enabled LLM/RAG Systems",
        t1_gap,
        [28.0, 24.0, 24.0, 22.0, 26.0, 26.0],
        center_cols={3},
        font_pt=8.0,
        full_width=True,
    )

    add_h2("2.2. Structured Telemetry Representation in LLMs")
    add_body(
        "Injecting structured numeric data alongside unstructured text presents persistent reasoning challenges [16, 25, 26]. "
        "Sui et al. [16] and Fatemi et al. [25] demonstrate that serialization format governs LLM structural comprehension. "
        "At the token level, Gruver et al. [17] show that standard subword tokenization fragments numerical magnitudes, while Sclar "
        "et al. [18] quantify wide LLM sensitivity to minor prompt-formatting changes. Furthermore, long-context studies show "
        "that distracting or poorly positioned context degrades context use across long inputs, as established in the lost-in-the-middle "
        "phenomenon [27] and contextual normalization analyses [15]. Intepe et al. [28] report that converting structured "
        "curriculum metadata into natural language prose improves RAG generation quality, motivating our empirical comparison of "
        "raw numbers, discrete rules, and prose descriptions in sensor-conditioned RAG."
    )

    add_h2("2.3. Automated RAG Evaluation and Judge Limitations")
    add_body(
        "Manual evaluation of RAG outputs is costly at scale, leading to widespread adoption of automated LLM-as-a-Judge frameworks "
        "such as RAGAS [19] and ARES [20]. RAGAS Faithfulness decomposes an answer into atomic claims and verifies each against "
        "retrieved_contexts, whereas LLMContextPrecisionWithoutReference (Context Utilization) scores whether retrieved chunks were "
        "useful for producing the answer, measuring rank-weighted retrieval-context precision rather than telemetry retention [19]. "
        "Roychowdhury et al. [21] show that enterprise RAG metrics often exhibit bimodal clustering near zero and one, "
        "motivating median, interquartile range (IQR), and zero-score failure reporting. Moreover, LLM judges exhibit position, "
        "verbosity, and intra-family self-enhancement biases [29, 30]. Using a cross-family judge (gpt-oss:120b evaluating "
        "gemma4:31b) mitigates, though does not eliminate, self-enhancement bias [30], and evaluating Faithfulness without sensor "
        "context introduces construct-validity risks audited directly in this study."
    )

    # ================= 3. METHODOLOGY =================
    add_h1("3. Methodology")
    add_body(
        "The experimental workflow comprises five stages: agronomic knowledge base construction, telemetry dataset and query suite "
        "design, hybrid retrieval and reranking implementation, sensor representation formatting, and paired quantitative plus "
        "forensic evaluation."
    )

    add_h2("3.1. Agronomic Knowledge Base Construction")
    add_body(
        "The knowledge base (KB) was compiled from 75 curated Indonesian and English agronomic documents and manuals covering NFT "
        "hydroponic system design, water quality management, AB Mix nutrient formulation, pH/EC calibration, and general leafy-crop "
        "cultivation. PDF documents were parsed using Mistral OCR 4, and embedded diagrams were converted into textual descriptions "
        "via a visual proxy step powered by gemma4:31b. Documents were split at section delimiters into 4,217 chunks targeting 512 "
        "tokens with 50-token overlap while preserving header and table context. Chunks were labeled by origin (indonesia_tropical "
        "vs. global), prefixed with 'search_document: ', embedded into 768-dimensional vectors using Nomic Embed Text v2 MoE [31], "
        "and indexed in Qdrant (hidroponik_nft_v3) using cosine distance. Topical auditing shows that specialized root "
        "diseases such as Pythium root rot are sparsely represented across the 75 source documents."
    )

    add_h2("3.2. Telemetry Dataset and Query Taxonomy")
    add_body(
        "The synthetic sensor dataset contains 60 telemetry profiles generated under random seed 42 (step1_generate_sensor.py): "
        "20 normal, 20 warning, and 20 critical records. To isolate individual parameter effects, warning and critical profiles "
        "enforce single-parameter deviations balanced across all five parameters and both deviation directions (2 low and 2 high "
        "records per parameter per severity level). Table 2 defines the gapless half-open classification boundaries implemented "
        "in helpers.py for leafy NFT crops (primarily lettuce and pakcoy, with water spinach and kailan also appearing in grower "
        "queries) [3, 4, 5, 6, 1]."
    )

    t2_thresh = [
        ["Param.", "Crit Low", "Warn Low", "Normal", "Warn High", "Crit High"],
        ["pH", "< 5.0", "[5.0, 5.5)", "[5.5, 6.5]", "(6.5, 7.0]", "> 7.0"],
        ["TDS (ppm)", "< 600", "[600, 800)", "[800, 1500]", "(1500, 1800]", "> 1800"],
        ["W-Temp (°C)", "< 15.0", "[15.0, 18.0)", "[18.0, 24.0]", "(24.0, 27.0]", "> 27.0"],
        ["A-Temp (°C)", "< 15.0", "[15.0, 20.0)", "[20.0, 30.0]", "(30.0, 35.0]", "> 35.0"],
        ["Humid (%)", "< 40", "[40, 50)", "[50, 70]", "(70, 85]", "> 85"],
    ]
    add_styled_table(
        "Table 2. Gapless NFT Hydroponic Sensor Thresholds for Leafy Crops (Adapted from [3, 4, 5, 6])",
        t2_thresh,
        [14.5, 10.5, 11.5, 12.0, 12.5, 10.5],
        center_cols={1, 2, 3, 4, 5},
        font_pt=7.0,
    )

    add_body(
        "We constructed 240 Indonesian evaluation questions (with English translations presented in this manuscript for readability) "
        "following a generate-then-filter workflow [32, 33] using gemma4:31b (temperature 0.7, relaxing retrieval rank or "
        "temperature in fallback passes if needed). The taxonomy comprises four non-overlapping query types (N = 60 each):\n"
        "1) T1 (Factoid-Direct): Short factual queries (<= 8 words) using technical KB terminology (e.g., \"Berapa lama periode pemantauan parameter kualitas air?\" / \"What is the water quality monitoring period?\").\n"
        "2) T2 (Factoid-Premise): Symptom-grounded factual queries (> 8 words; observed 10-19 words) naming a crop without technical jargon (e.g., \"Pakcoy aku layu, daunnya menguning, dan akarnya coklat. Ada apa ini?\" / \"My pakcoy is wilting, yellowing, and has brown roots. What is going on?\").\n"
        "3) T3 (OpenEnded-Direct): Multi-step analytical queries using domain terminology (observed 10-18 words).\n"
        "4) T4 (OpenEnded-Premise): Conversational grower complaints (<= 3 sentences; observed 11-23 words) describing visible symptoms without technical parameter names."
    )
    add_body(
        "T1 and T3 candidates underwent top-k retrieval verification against their source chunk, while T2 and T4 underwent "
        "technical-term blacklist filtering (blocking pH, TDS, EC, ppm, and Indonesian equivalents), minimum word-count "
        "validation, and cross-question deduplication. Questions were paired across the 60 sensor profiles in a non-crossed "
        "scenario assignment (normal n=74, warning n=82, critical n=84), and crossed identically across Strategies A, B, and C "
        "(240 × 3 = 720 responses). Reference ground_truth answers were synthesized during dataset creation at temperature 0.0, "
        "but are not used by the two reference-free RAGAS metrics reported in this study."
    )

    add_h2("3.3. Hybrid Retrieval, Region Cascade, and Reranking")
    add_body(
        "In the deployed pipeline (rag_engine_v2.py and quick_wins_rag.py), the telemetry block and user question are "
        "concatenated as combined_query = sensor_block + \"\\n\\n\" + question and passed directly to the hybrid retriever and "
        "reranker, while sensor_block is also injected into the generator prompt (Figure 1). Consequently, telemetry formatting "
        "affects both document retrieval and response generation."
    )

    add_figure(
        "manuscript/pics/rag_architecture.png",
        "Figure 1. Architecture and data flow of the sensor-conditioned RAG assistant and RAGAS v0.4.3 evaluation pipeline. "
        "The telemetry block enters both the hybrid retriever (via combined_query) and the LLM generator, whereas RAGAS "
        "evaluates responses against the top-5 retrieved KB chunks only (sensor block excluded).",
        fig_width_mm=146.0,
        full_width=True,
    )

    add_body(
        "First, sparse lexical retrieval uses BM25Okapi [34] over lowercased regex word tokens (\\w+) from all 4,217 chunks "
        "with default library parameters (k1 = 1.5, b = 0.75):"
    )
    add_equation([
        ("Score", False), ("BM25", False, True), ("(D, Q) = ∑ IDF(q", True), ("i", True, True),
        (") · [f(q", True), ("i", True, True), (", D)(k", True), ("1", False, True),
        (" + 1)] / [f(q", True), ("i", True, True), (", D) + k", True), ("1", False, True),
        ("(1 - b + b|D|/avgdl)]", True),
    ], 1, size_pt=8.5)

    add_body(
        "Second, dense retrieval computes cosine similarity [31] between the 'search_query:'-prefixed 768-dimensional query "
        "vector q and stored chunk vectors d:"
    )
    add_equation([
        ("Cosine Sim(q, d) = (q · d) / (||q|| ||d||)", True),
    ], 2, size_pt=9.0)

    add_body(
        "Third, the top 2 × initial_k (20) BM25 candidates and 20 dense candidates are fused via Reciprocal Rank Fusion "
        "(RRF, k = 60) [35], returning the top initial_k = 10 candidates:"
    )
    add_equation([
        ("RRF(D) = ∑", True), ("r ∈ {BM25, Dense}", False, True), (" 1 / (k + rank", True), ("r", True, True), ("(D))", True),
    ], 3, size_pt=9.0)

    add_body(
        "A region-gating cascade checks for Indonesian climate or local-crop keywords; when triggered, it filters for "
        "indonesia_tropical chunks first and falls back to global search if no candidate meets the normalized score threshold "
        "0.15 (retaining top-1 fallback if all scores fall below 0.15). Finally, the 10 candidates are re-ranked by "
        "cross-encoder/ms-marco-MiniLM-L-6-v2 [36, 37], retaining the top-5 chunks:"
    )
    add_equation([
        ("S", True), ("CE", False, True), ("(Q, D) = σ(W · Transformer([Q; D]))", True),
    ], 4, size_pt=9.0)

    add_h2("3.4. Sensor Content Representation Strategies")
    add_body(
        "For an identical sensor reading (e.g., critical profile S042), the three strategies format sensor_block as follows "
        "(English gloss added in parentheses for Strategy C):\n"
        "• Strategy A (Raw): Injects raw numeric key-value pairs under 'Current sensor readings:': pH: 4.11, TDS: 1044.0 ppm, "
        "Water temp: 18.4°C, Air temp: 22.4°C, Humidity: 56.0%.\n"
        "• Strategy B (Rule-Based): Maps each reading to deterministic threshold labels from Table 2 under 'System status:': "
        "pH: Critical Low, TDS: Normal, Water temp: Normal, Air temp: Normal, Humidity: Normal.\n"
        "• Strategy C (Natural Language): Passes the Strategy B status labels to an auxiliary gemma4:31b call via Ollama Cloud "
        "at temperature = 0.0, generating 2-3 Indonesian sentences describing visible plant-room observations while forbidding "
        "parameter names and digits (e.g., \"Tanaman terlihat layu dan warna daunnya mulai menguning tidak sehat. Kondisi ini "
        "tampak mengkhawatirkan dan butuh penanganan segera agar tanaman tidak mati.\" / \"The plants look wilted and their "
        "leaves are turning an unhealthy yellow. This condition looks concerning and needs immediate attention so the plants do not die.\")."
    )

    add_h2("3.5. Generator, Judge Configuration, and RAGAS Metrics")
    add_body(
        "All 720 answers were generated in Indonesian using gemma4:31b via Ollama Cloud (temperature = 0.1, top_p = 0.9, "
        "num_predict = 1024) with the conversational v2 system prompt (rag_engine_v2.py; Appendix A). Automated scoring used "
        "RAGAS v0.4.3 default prompts (Faithfulness and LLMContextPrecisionWithoutReference) powered by cross-family judge "
        "gpt-oss:120b via Ollama Cloud with the JUDGE_LANGUAGE_GUARD instruction prepended to enforce accurate evaluation of "
        "Indonesian claims and contexts. Service-side Ollama Cloud defaults were used for num_ctx, quantization, and reasoning "
        "settings because these fields are not exposed by the cloud wrapper. In all evaluation runs, retrieved_contexts passed to RAGAS "
        "contained only the top-5 KB chunks and excluded sensor_block."
    )
    add_body(
        "Faithfulness (F) decomposes response A into m atomic claims and scores binary support v_i ∈ {0, 1} against retrieved chunks C:"
    )
    add_equation([
        ("F = (∑", True), ("i=1", False, True), ("m", True, False, True), (" v", True), ("i", True, True), (") / m", True),
    ], 5, size_pt=9.0)
    add_body(
        "If m = 0, F would be undefined; forensic inspection confirmed m > 0 for all 720 responses (0 empty-claim cases and "
        "0 NaN values). Context Utilization (CU) evaluates rank-weighted precision across the K = 5 retrieved chunks (v_k ∈ {0, 1}):"
    )
    add_equation([
        ("Precision@k = (1/k) ∑", True), ("i=1", False, True), ("k", True, False, True), (" v", True), ("i", True, True),
        (",   CU = [∑", True), ("k=1", False, True), ("K", True, False, True), (" (Precision@k × v", True), ("k", True, True),
        (")] / [∑", True), ("k=1", False, True), ("K", True, False, True), (" v", True), ("k", True, True), ("]", True),
    ], 6, size_pt=8.2)
    add_body(
        "When ∑ v_k = 0 (no chunk deemed useful), RAGAS assigns CU = 0.0, which defines retrieval-miss failure. As a worked "
        "example for K = 3 with v_1 = 1, v_2 = 0, v_3 = 1, Precision@1 = 1, Precision@2 = 1/2, Precision@3 = 2/3, yielding "
        "CU = (1 + 2/3) / 2 = 0.833."
    )
    add_body(
        "Because score distributions are bimodal and zero-inflated [21], we report medians with 10,000-iteration cluster "
        "bootstrap 95% confidence intervals (CIs), IQRs, and exact zero-score failure rates (== 0.0) with Wilson 95% CIs, "
        "alongside ECDF sensitivity checks at τ ∈ {0.0, 0.1, 0.2, 0.3}. Paired inferential tests comprise Friedman tests "
        "(Kendall's W), Holm-corrected Wilcoxon signed-rank tests with matched-pairs rank-biserial correlation r_rb [38], "
        "Cochran's Q with Holm-corrected McNemar tests for zero-score failure rates, Aligned Rank Transform (ART) mixed-effects "
        "ANOVA [39], and two-part hurdle models (cluster-robust logistic on P(Y = 0) plus REML linear mixed model on Y > 0)."
    )

    # ================= 4. RESULTS =================
    add_h1("4. Results")
    add_body(
        "All quantitative results in this section are computed directly from the unified 720-row evaluation artifact "
        "(results_final.csv, SHA-256 856b0078...) and enriched forensic dataset (results_enriched.csv, SHA-256 2aed23de...)."
    )

    add_h2("4.1. Overall Performance and Paired Hypothesis Tests")
    add_body(
        "Table 3 summarizes aggregate medians, IQRs, and exact zero-score failure rates (== 0.0), Figure 2 displays the bimodal "
        "score distributions via bounded raincloud plots, and Table 4 reports all omnibus and pairwise paired statistical tests."
    )

    t3_overall = [
        ["Strategy", "Faith. Med [95% CI]", "Faith. IQR", "F==0 % [95% CI]", "CU Med [95% CI]", "CU IQR", "CU==0 % [95% CI]"],
        ["A (Raw)", "0.119 [0.095, 0.150]", "0.313", "26.7 [21.5, 32.6]", "0.700 [0.614, 0.756]", "0.583", "13.8 [10.0, 18.7]"],
        ["B (Rule-Based)", "0.222 [0.188, 0.286]", "0.371", "12.9 [9.3, 17.8]", "0.333 [0.329, 0.478]", "0.439", "21.7 [16.9, 27.3]"],
        ["C (Natural Language)", "0.342 [0.308, 0.391]", "0.371", "5.8 [3.5, 9.6]", "0.000 [0.000, 0.000]", "0.500", "65.0 [58.8, 70.8]"],
    ]
    add_styled_table(
        "Table 3. Overall Performance Across Sensor Representation Strategies (N = 240 Paired Questions per Strategy)",
        t3_overall,
        [28.0, 24.0, 12.0, 25.0, 24.0, 12.0, 25.0],
        center_cols={1, 2, 3, 4, 5, 6},
        font_pt=8.0,
        note_text="Note: Medians and 95% CIs use 10,000-iteration cluster bootstrap; failure rate CIs use Wilson score intervals. Means (SD): Faithfulness A = 0.201 (0.227), B = 0.287 (0.243), C = 0.400 (0.258); CU A = 0.623 (0.347), B = 0.411 (0.314), C = 0.249 (0.376). Zero counts: F (64, 31, 14/240); CU (33, 52, 156/240).",
        full_width=True,
    )

    add_figure(
        "manuscript/pics/faith_cu_distribution.png",
        "Figure 2. Bounded raincloud distributions of Faithfulness and Context Utilization scores across the three strategies "
        "(n = 240 per strategy), showing half-violin density, individual non-zero and zero-score observations, interquartile "
        "range (IQR), and median.",
        fig_width_mm=144.0,
        full_width=True,
    )

    t4_stats = [
        ["Metric / Scope", "Test", "Comparison", "Statistic", "p_Holm", "Effect Size", "Paired Mean Diff [95% CI]"],
        ["Faithfulness", "Friedman", "A vs. B vs. C", "chi2=81.24", "2.29e-18", "W=0.169", "--"],
        ["Faithfulness", "Wilcoxon", "A vs. B", "W=8252.5", "1.61e-6", "r_rb=-0.368", "-0.086 [-0.122, -0.050]"],
        ["Faithfulness", "Wilcoxon", "A vs. C", "W=4356.0", "3.92e-19", "r_rb=-0.683", "-0.199 [-0.236, -0.162]"],
        ["Faithfulness", "Wilcoxon", "B vs. C", "W=8802.5", "1.61e-6", "r_rb=-0.370", "-0.113 [-0.154, -0.072]"],
        ["Faith. Fail==0", "Cochran's Q", "A vs. B vs. C", "Q=42.15", "7.03e-10", "Range 20.8 pp", "--"],
        ["Faith. Fail==0", "McNemar", "A vs. B", "chi2=14.03", "3.60e-4", "+13.8 pp", "Disc. b=53, c=20"],
        ["Faith. Fail==0", "McNemar", "A vs. C", "chi2=35.31", "8.44e-9", "+20.8 pp", "Disc. b=59, c=9"],
        ["Faith. Fail==0", "McNemar", "B vs. C", "chi2=5.95", "0.0147", "+7.1 pp", "Disc. b=30, c=13"],
        ["Context Util.", "Friedman", "A vs. B vs. C", "chi2=96.79", "9.59e-22", "W=0.202", "--"],
        ["Context Util.", "Wilcoxon", "A vs. B", "W=4862.0", "4.87e-13", "r_rb=+0.577", "+0.213 [+0.162, +0.263]"],
        ["Context Util.", "Wilcoxon", "A vs. C", "W=2830.0", "9.12e-21", "r_rb=+0.749", "+0.374 [+0.313, +0.434]"],
        ["Context Util.", "Wilcoxon", "B vs. C", "W=6298.5", "8.45e-7", "r_rb=+0.398", "+0.161 [+0.102, +0.221]"],
        ["CU Fail==0", "Cochran's Q", "A vs. B vs. C", "Q=155.66", "1.58e-34", "Range 51.3 pp", "--"],
        ["CU Fail==0", "McNemar", "A vs. B", "chi2=5.89", "0.0152", "-7.9 pp", "Disc. b=18, c=37"],
        ["CU Fail==0", "McNemar", "A vs. C", "chi2=104.08", "5.82e-24", "-51.3 pp", "Disc. b=10, c=133"],
        ["CU Fail==0", "McNemar", "B vs. C", "chi2=75.78", "6.35e-18", "-43.3 pp", "Disc. b=18, c=122"],
        ["Euclidean d_i", "Friedman", "A vs. B vs. C", "chi2=12.96", "0.00153", "W=0.027", "--"],
        ["Euclidean d_i", "Wilcoxon", "A vs. B", "W=12735.5", "0.235", "r_rb=-0.089", "-0.022 [-0.063, +0.019]"],
        ["Euclidean d_i", "Wilcoxon", "A vs. C", "W=10126.0", "5.04e-4", "r_rb=-0.282", "-0.085 [-0.129, -0.039]"],
        ["Euclidean d_i", "Wilcoxon", "B vs. C", "W=11423.5", "0.0128", "r_rb=-0.203", "-0.062 [-0.111, -0.014]"],
    ]
    add_styled_table(
        "Table 4. Paired Non-Parametric Omnibus and Post-Hoc Statistical Tests (N = 240 Paired Questions)",
        t4_stats,
        [22.0, 18.0, 19.0, 19.0, 16.0, 21.0, 35.0],
        center_cols={3, 4, 5, 6},
        font_pt=7.5,
        note_text="Note: Matched-pairs rank-biserial correlation r_rb [38] is positive when first strategy exceeds second. Paired median diffs: F A vs B -0.067 [-0.091, -0.038], A vs C -0.198 [-0.234, -0.152], B vs C -0.095 [-0.125, -0.051]; CU A vs B +0.208 [+0.117, +0.285], A vs C +0.430 [+0.310, +0.500], B vs C +0.200 [+0.027, +0.250].",
        full_width=True,
    )

    add_body(
        "Friedman tests confirm statistically significant paired differences across strategies for both Faithfulness (chi2_F = 81.24, "
        "p = 2.29e-18, W = 0.169) and Context Utilization (chi2_F = 96.79, p = 9.59e-22, W = 0.202). All six pairwise Wilcoxon "
        "signed-rank comparisons remain significant after Holm correction (p_Holm <= 1.61e-6). Strategy C achieves the highest "
        "Faithfulness (median 0.342, 5.8% failure rate), outperforming Strategy B (median 0.222, 12.9%, r_rb = -0.370) and "
        "Strategy A (median 0.119, 26.7%, r_rb = -0.683). Conversely, Strategy A achieves the highest Context Utilization "
        "(median 0.700, 13.8% failure rate), exceeding Strategy B (median 0.333, 21.7%, r_rb = +0.577) and "
        "Strategy C (median 0.000, 65.0% failure rate, r_rb = +0.749). Cochran's Q and all pairwise McNemar-Holm tests confirm "
        "significant divergence in zero-score failure rates on both metrics. As illustrated by the ECDF curves in Figure 3, "
        "varying the failure cutoff across τ = 0.0, 0.1, 0.2, 0.3 preserves identical strategy rank orderings: cumulative failure "
        "at τ = 0.3 rises to 73.8% (A), 59.2% (B), and 42.9% (C) for Faithfulness, and 20.4% (A), 38.8% (B), and 67.9% (C) for "
        "Context Utilization."
    )

    add_figure(
        "manuscript/pics/ecdf_sensitivity.png",
        "Figure 3. Empirical cumulative distribution functions (ECDF) for Faithfulness and Context Utilization showing "
        "failure-rate stability across sensitivity thresholds τ = 0.0, 0.1, 0.2, 0.3.",
        fig_width_mm=144.0,
        full_width=True,
    )

    add_h2("4.2. Performance Under Escalating Sensor Scenarios")
    add_body(
        "Table 5 and Figure 4 present performance stratified by sensor scenario (normal n=74, warning n=82, critical n=84). "
        "Because normal baseline medians for Strategy C's Context Utilization equal 0.000, percentage changes from normal are "
        "reported transparently on group means alongside absolute median shifts."
    )

    t5_scen = [
        ["Metric / Strategy", "Normal", "Warning", "Critical", "Mean Δ%"],
        ["Faithfulness: Median (Mean)", "", "", "", ""],
        ["Strategy A (Raw)", "0.231 (0.280)", "0.100 (0.166)", "0.080 (0.165)", "-41.1%"],
        ["Strategy B (Rule-Based)", "0.354 (0.398)", "0.167 (0.252)", "0.167 (0.222)", "-44.2%"],
        ["Strategy C (Natural Language)", "0.359 (0.428)", "0.351 (0.399)", "0.308 (0.376)", "-12.3%"],
        ["Context Utilization: Median (Mean)", "", "", "", ""],
        ["Strategy A (Raw)", "0.887 (0.773)", "0.517 (0.542)", "0.679 (0.570)", "-26.2%"],
        ["Strategy B (Rule-Based)", "0.583 (0.531)", "0.250 (0.334)", "0.333 (0.379)", "-28.7%"],
        ["Strategy C (Natural Language)", "0.000 (0.311)", "0.000 (0.209)", "0.000 (0.235)", "-24.5%"],
        ["Per-Response Euclidean d_i: Med [IQR]", "", "", "", ""],
        ["Strategy A (Raw)", "0.810 [0.286]", "1.005 [0.334]", "0.996 [0.221]", "--"],
        ["Strategy B (Rule-Based)", "0.789 [0.443]", "1.080 [0.300]", "1.099 [0.365]", "--"],
        ["Strategy C (Natural Language)", "1.034 [0.365]", "1.118 [0.248]", "1.084 [0.312]", "--"],
    ]
    add_styled_table(
        "Table 5. Per-Scenario Performance Across Normal (n=74), Warning (n=82), and Critical (n=84) Telemetry",
        t5_scen,
        [22.5, 13.0, 13.0, 13.0, 10.0],
        center_cols={1, 2, 3, 4},
        font_pt=6.8,
        hdr_rows={0, 1, 5, 9},
    )

    add_figure(
        "manuscript/pics/scenario_comparison.png",
        "Figure 4. Scenario-stratified score distributions (bounded violin density, median, and 95% bootstrap CI) across "
        "Normal (n = 74), Warning (n = 82), and Critical (n = 84) conditions.",
        fig_width_mm=144.0,
        full_width=True,
    )

    add_body(
        "Across scenarios, Faithfulness declines from normal to critical in all strategies: mean Faithfulness drops by 41.1% "
        "in Strategy A (0.280 to 0.165; median 0.231 to 0.080, -65.3%) and 44.2% in Strategy B (0.398 to 0.222; median 0.354 "
        "to 0.167, -52.9%), compared with 12.3% in Strategy C (0.428 to 0.376; median 0.359 to 0.308, -14.2%). Mean Context "
        "Utilization drops by 26.2% in A (0.773 to 0.570), 28.7% in B (0.531 to 0.379), and 24.5% in C (0.311 to 0.235), "
        "while C's median CU stays at 0.000 in every scenario."
    )
    add_body(
        "ART mixed-effects ANOVA [39] confirms significant main effects of scenario (F(2,237) = 12.26, p = 8.61e-6, "
        "eta_p2 = 0.094) and strategy (F(2,474) = 19.45, p = 7.64e-9) on Faithfulness, and likewise on Context Utilization "
        "(scenario F = 15.85, p = 3.48e-7; strategy F = 35.38, p = 4.78e-15). However, the rank-based strategy × scenario "
        "interaction does not reach significance at α = 0.05 for Faithfulness (F(4,474) = 2.27, p = 0.0610) or CU "
        "(F(4,474) = 2.26, p = 0.0616), whereas the two-part hurdle zero-inflation logistic component detects a significant "
        "strategy × scenario interaction on P(CU = 0) (Wald chi2 = 10.62, p = 0.0312), reflecting sharper zero-CU escalation "
        "under stress for A (1.4% normal to 19.5%/19.0% warning/critical) and B (13.5% to 28.0%/22.6%) relative to C's already "
        "saturated failure floor (62.2% to 69.5%/63.1%)."
    )
    add_body(
        "Evaluating joint proximity to the ideal coordinate (1.0, 1.0) via per-response Euclidean distance "
        "d_i = sqrt((1 - F_i)^2 + (1 - CU_i)^2) (Figure 5) reveals a significant strategy × scenario interaction "
        "(ART F(4,474) = 3.78, p = 0.00488, eta_p2 = 0.031). Under normal telemetry, Strategy B (0.789) and Strategy A (0.810) "
        "do not differ significantly (p_Holm = 0.971), and both are significantly closer to (1,1) than Strategy C (1.034, "
        "p_Holm < 0.001). Under warning and critical stress, A and B degrade toward d_i ≈ 1.00-1.10, eliminating overall "
        "strategy differences within warning (Friedman p = 0.209) and critical (Friedman p = 0.547) subsets."
    )

    add_figure(
        "manuscript/pics/arrow_plot.png",
        "Figure 5. Median strategy trajectory across Normal (Nm), Warning (Wn), and Critical (Cr) scenarios, annotated with "
        "per-response Euclidean distance (median [IQR]) to the ideal coordinate (1.0, 1.0)."
    )

    add_h2("4.3. Performance Across Farmer Query Taxonomy (T1-T4)")
    add_body(
        "Table 6 reports metric medians and zero-score failure rates across T1-T4 (n = 60 paired questions per type). Context "
        "Utilization exhibits a significant strategy × query type interaction (ART F(6,472) = 6.38, p = 1.80e-6, "
        "eta_p2 = 0.075; hurdle zero-logistic Wald chi2 = 103.79, p = 4.05e-20). Strategy A attains its highest Context "
        "Utilization on symptom-based queries T2 (0.804, 0.0% failure) and T4 (0.887, 3.3% failure), whereas its CU drops on "
        "abstract T1 queries (0.408, 30.0% failure). Conversely, Strategy C suffers 0.000 median CU across T2 (56.7% failure), "
        "T3 (78.3% failure), and T4 (75.0% failure), with T1 reaching median 0.100 (50.0% failure). Strategy B is not invariant "
        "across types: its CU median shifts from 0.200 on T1 (33.3% failure) to 0.583 on T4 (15.0% failure), while its "
        "Faithfulness ranges from 0.190 (T2) to 0.286 (T1). For Faithfulness, the rank-based strategy × query type "
        "interaction is non-significant (F(6,472) = 1.08, p = 0.373), though the hurdle zero-logistic interaction is significant "
        "(chi2 = 100.87, p = 1.66e-19) because Strategy C records 0.0% zero-Faithfulness failures on T2 and T4 compared with "
        "35.0% and 21.7% for Strategy A."
    )

    t6_types = [
        ["Strategy", "Metric", "T1 (Fact)", "T2 (Symp)", "T3 (Open)", "T4 (Comp)"],
        ["A (Raw)", "Faith.", "0.174 (26.7)", "0.089 (35.0)", "0.193 (23.3)", "0.108 (21.7)"],
        ["", "CU", "0.408 (30.0)", "0.804 (0.0)", "0.558 (21.7)", "0.887 (3.3)"],
        ["B (Rule-Based)", "Faith.", "0.286 (16.7)", "0.190 (10.0)", "0.222 (11.7)", "0.226 (13.3)"],
        ["", "CU", "0.200 (33.3)", "0.500 (11.7)", "0.333 (26.7)", "0.583 (15.0)"],
        ["C (Natural Language)", "Faith.", "0.333 (10.0)", "0.304 (0.0)", "0.472 (13.3)", "0.362 (0.0)"],
        ["", "CU", "0.100 (50.0)", "0.000 (56.7)", "0.000 (78.3)", "0.000 (75.0)"],
    ]
    add_styled_table(
        "Table 6. Metric Breakdown Across Query Taxonomy T1-T4 (n = 60 Paired Questions per Type)",
        t6_types,
        [13.5, 7.5, 12.5, 12.5, 12.5, 12.5],
        center_cols={2, 3, 4, 5},
        font_pt=6.8,
        note_text="Note: Values denote Median (Fail == 0 %)."
    )

    add_h2("4.4. Forensic Audit of Retrieval, Verbosity, Sensor Artifacts, and Failure Modes")
    add_body(
        "Forensic auditing of results_enriched.csv yields five forensic findings:\n"
        "1) Top-5 Retrieval Overlap: Across all 240 paired questions, identical top-5 retrieved_contexts across A, B, and C "
        "occur 0 times (0.00%, both ordered and set-wise). Pairwise Jaccard similarity is low between A and B (mean 0.0948, "
        "median 0.1111; extrapolated RBO p = 0.9 mean 0.1368) and B and C (Jaccard mean 0.0354, median 0.0000; RBO 0.0434), and "
        "collapses nearly to zero between A and C (Jaccard mean 0.0046, median 0.0000; RBO 0.0056). This confirms that "
        "telemetry text inside combined_query directly alters retrieved passages.\n"
        "2) Verbosity and Claim Count: Strategy A generates the longest responses (mean 184.4 words, SD 76.8; mean 18.6 atomic "
        "claims m) compared with Strategy B (137.4 words, SD 52.7; m = 15.4) and Strategy C (140.9 words, SD 54.0; m = 14.2). "
        "Across all 720 responses, Faithfulness correlates negatively with claim count m (Spearman rho = -0.223, p = 1.42e-9) and "
        "word count (rho = -0.145, p = 9.71e-5), whereas Context Utilization correlates positively with word count (rho = +0.330, "
        "p = 9.07e-20). Overall Faithfulness and CU are uncorrelated (rho = -0.011, p = 0.762).\n"
        "3) Sensor-Dependency Stratification: Linguistic classification of grower observational markers partitions the 240 pairs "
        "into sensor_dependent (N = 120, 100% concordant with T2+T4) and sensor_independent (N = 120, 100% concordant with T1+T3) "
        "subsets. On sensor_dependent queries, Strategy A attains CU median 0.850 (1.7% failure) vs. C's 0.000 (65.8% failure; "
        "Friedman p = 8.04e-16, W = 0.290), while C leads Faithfulness (0.327, 0.0% fail vs. A's 0.098, 28.3% fail; p = 3.64e-14, "
        "W = 0.258). On sensor_independent queries, overall strategy differences persist (p < 1e-5) but shrink (W = 0.107 for F, "
        "0.126 for CU), and A vs. B Faithfulness is non-significant (p_Holm = 0.166).\n"
        "4) Strategy C Transformation Fidelity: Across 240 rows (167 unique NL texts), Strategy C exhibits 0% numeric digits, %, "
        "°C, pH, TDS, EC, or ppm leaks. However, the Indonesian parameter word 'suhu' (temperature) leaks in 20/240 (8.3%, 15 "
        "sensors) and 'kelembapan' (humidity) in 1/240 (0.4%, S058). In addition, while 100.0% (74/74) of normal texts use "
        "healthy posture framing without stress cues, 89.0% (73/82) of warning texts and 73.8% (62/84) of critical texts exhibit "
        "mixed healthy-plus-stress framing (preserving healthy cues like segar/kokoh alongside stress cues).\n"
        "5) RAGAS Sensor-Citation Artifact and Failure Taxonomy: In 0/720 (0.00%) evaluations did retrieved_contexts contain "
        "sensor_content. Yet judge Faithfulness reasons reference sensor readings or parameters in 95.0% (228/240) of Strategy A, "
        "92.1% (221/240) of Strategy B, and 84.2% (202/240) of Strategy C responses. Across all [NOT SUPPORTED] verdicts, 54.35% "
        "(1,986/3,654) in Strategy A, 42.99% (1,150/2,675) in Strategy B, and 24.41% (518/2,122) in Strategy C concern sensor "
        "readings or parameters. Table 7 quantifies the resulting mutually exclusive failure-mode taxonomy across all 240 paired "
        "items per strategy.\n"
        "6) Deterministic Anomaly Detection and Sensitivity Bounds: Evaluating all 166 warning and critical queries against "
        "ground-truth labels in sensor_dataset.json via domain parameter-and-direction lexicons (Table 8) shows that Strategy B "
        "achieves the highest joint detection accuracy (90.36%, rising to 94.67% on sensor_dependent T2+T4), outperforming "
        "Strategy A (83.13%) and Strategy C (78.31%; Cochran's Q = 12.67, p = 0.0018; McNemar B vs. C p_Holm = 0.0034, A vs. B "
        "p_Holm = 0.0453). On the 74 normal queries, non-conditional false-alarm warnings occur in 14.86% (11/74) of Strategy A, "
        "6.76% (5/74) of B, and 4.05% (3/74) of C (Q = 8.67, p = 0.0131). On deterministic Faithfulness sensitivity bounds parsed "
        "from all 720 claim logs, excluding sensor-related unsupported claims (F_excl, setting 4 all-sensor cases to 1.0) lifts "
        "medians to 0.286 (A), 0.412 (B), and 0.500 (C) while preserving C > B > A (Friedman p = 4.49e-8), whereas crediting all "
        "sensor claims as supported (F_credit upper bound) elevates Strategy A to 0.689 (0.83% zero-fail), above B (0.667, 0.00%) "
        "and C (0.647, 0.42%; Friedman p = 0.0018; A vs. C p_Holm = 0.0020, r_rb = +0.261).\n"
        "7) Prompt Token Length Audit: Using a conservative token estimator max(1.35 * words, chars / 3.8), generator input "
        "prompts span a median of 3,560 tokens (P95 11,426, max 15,075) and RAGAS judge prompts span a median of 4,096 tokens "
        "(P95 11,955, max 15,556; 50.0% exceeding 4,096 and 13.8% [99/720] exceeding 8,192 tokens, highest in Strategy C at "
        "33.75% > 8,192 due to long drifted KB chunks). Judge token length shows no correlation with F = 0 failures (Spearman "
        "rho = -0.041, p = 0.278) and only a weak correlation with CU = 0 (rho = +0.121, p = 0.0012), indicating that "
        "zero-Faithfulness failures are not driven by silent 4k/8k context truncation."
    )

    t7_tax = [
        ["Failure Mode", "Strat. A", "Strat. B", "Strat. C"],
        ["Double Failure (F=0, CU=0)", "19 (7.9%)", "16 (6.7%)", "11 (4.6%)"],
        ["Retrieval Miss Only (F>0, CU=0)", "14 (5.8%)", "36 (15.0%)", "145 (60.4%)"],
        ["Grounding Fail w/ Ctx (F=0, CU>0)", "45 (18.8%)", "15 (6.3%)", "3 (1.3%)"],
        ["Partial Non-Zero (F>0, CU>0)", "162 (67.5%)", "173 (72.1%)", "81 (33.8%)"],
    ]
    add_styled_table(
        "Table 7. Quantified Failure-Mode Taxonomy Across Strategies (N = 240 per Strategy)",
        t7_tax,
        [29.5, 14.0, 14.0, 14.0],
        center_cols={1, 2, 3},
        font_pt=7.0,
        note_text="Note: Pathology-keyword queries (n = 21 per strategy) appear across modes: in Strategy A, 4/21 fall in F=0 and 2/21 in CU=0; in Strategy C, 0/21 fall in F=0 and 11/21 fall in Retrieval Miss Only."
    )

    t8_zero = [
        ["Extension Metric (Scope)", "Strat. A", "Strat. B", "Strat. C", "Paired Test"],
        ["Param. ID % (W+C, n=166)", "90.96", "91.57", "84.94", "Q=6.53, p=0.0382"],
        ["Joint Param.+Dir. % (n=166)", "83.13", "90.36", "78.31", "Q=12.67, p=0.0018"],
        ["Joint Detect. T2+T4 % (n=75)", "90.67", "94.67", "86.67", "Q=2.70, p=0.259"],
        ["Joint Detect. T1+T3 % (n=91)", "76.92", "86.81", "71.43", "Q=10.79, p=0.0045"],
        ["Normal False-Alarm % (n=74)", "14.86", "6.76", "4.05", "Q=8.67, p=0.0131"],
        ["F_raw Med (0%-fail %)", "0.119 (26.7)", "0.222 (12.9)", "0.342 (5.8)", "chi2=81.24, p=2.29e-18"],
        ["F_excl Med (0%-fail %)", "0.286 (25.8)", "0.412 (12.5)", "0.500 (5.4)", "chi2=33.84, p=4.49e-8"],
        ["F_credit Med (0%-fail %)", "0.689 (0.8)", "0.667 (0.0)", "0.647 (0.4)", "chi2=12.65, p=0.0018"],
    ]
    add_styled_table(
        "Table 8. Zero-Cost Deterministic Anomaly Detection and Sensor-Adjusted Faithfulness Sensitivity Bounds",
        t8_zero,
        [22.5, 10.5, 10.5, 10.5, 17.5],
        center_cols={1, 2, 3},
        font_pt=6.4,
    )

    # ================= 5. DISCUSSION =================
    add_h1("5. Discussion")

    add_h2("5.1. Mechanisms Behind the Groundedness vs. Retrieval-Drift Trade-Off")
    add_body(
        "The forensic audit explains the divergence between Strategy A's higher Context Utilization and Strategy C's "
        "higher Faithfulness. Because combined_query prepends sensor_block to the user question, telemetry directly steers "
        "hybrid retrieval: top-5 Jaccard overlap between Strategy A and Strategy C is only 0.0046. In Strategy A, raw parameter "
        "labels and numeric values act as domain anchors in BM25 and dense queries, yielding 67.5% partial non-zero responses "
        "and only 5.8% Retrieval Miss Only (14/240). Conversely, Strategy C replaces technical parameter names with qualitative "
        "plant-room prose, diluting technical retrieval cues and triggering 60.4% Retrieval Miss Only (145/240; 65.0% total CU=0)."
    )
    add_body(
        "At the same time, three measurement and structural effects explain why Strategy C attains higher raw Faithfulness (0.342) "
        "despite 65.0% zero Context Utilization. First, standard RAGAS Faithfulness excludes sensor_block from retrieved_contexts. "
        "Whenever the generator fulfills the system prompt by diagnosing the user's sensor readings (e.g., citing pH 4.11 or "
        "TDS 1044 ppm), the judge marks those claims [NOT SUPPORTED] against KB-only chunks. Because Strategy A encourages "
        "explicit numerical sensor citations (54.35% of unsupported claims are sensor-related, and 95.0% of A's judge rationales "
        "mention sensor data), Strategy A accumulates more Grounding Failure with Context cases (18.8%, 45/240 vs. 1.3% in Strategy C). Under deterministic sensitivity bounds, simply removing sensor claims (F_excl) preserves Strategy C's lead (0.500 vs. 0.286), whereas crediting all sensor claims as supported (F_credit upper bound) lifts Strategy A to 0.689 (0.83% zero-fail), above B (0.667) and C (0.647). Second, Strategy C "
        "produces shorter responses with fewer atomic claims (m = 14.2 vs. 18.6 in A), and claim count correlates negatively with "
        "Faithfulness (rho = -0.223). When retrieval misses on CU = 0 cases, Strategy C often outputs general agronomic advice "
        "drawn from parametric memory that still happens to overlap partially with unranked KB passages, yielding positive F even "
        "when the judge deems no chunk strictly required for answering (Retrieval Miss Only). Third, deterministic anomaly checks show a practical strength of Strategy B: categorical tags deliver the highest joint parameter-and-direction accuracy (90.36% overall; 94.67% on T2+T4) without Strategy A's unit-conversion false alarms under normal conditions (14.86% vs. 6.76% in B). One plausible explanation for "
        "remaining non-sensor errors in Strategy A under stress is that uncurated numeric tokens fragment subword tokenization "
        "[17] and compete with document context [27, 15], though confirming internal attention allocation requires probing beyond "
        "the scope of this black-box evaluation."
    )

    add_h2("5.2. Operational Sensor Stress and Transformation Caveats")
    add_body(
        "Under escalating stress (normal to critical), all strategies degrade in Euclidean proximity to (1,1) (Figure 5), with "
        "no statistically significant overall d_i separation in warning (p = 0.209) or critical (p = 0.547) states. Strategy B "
        "does not dominate either metric overall and degrades in Faithfulness (-44.2% mean drop), showing that bare "
        "categorical labels strip away both numerical precision and symptom context. Meanwhile, Strategy C's auxiliary LLM "
        "introduces transformation noise: 8.3% suhu leakage and 89.0% (warning) / 73.8% (critical) mixed healthy-plus-stress "
        "framing. Because single-parameter deviation profiles leave four of five parameters normal, Strategy C frequently opens with reassuring "
        "posture cues before mentioning localized stress, which can soften urgency under critical faults."
    )

    add_h2("5.3. Verified Qualitative Audits")
    add_body(
        "To illustrate these mechanisms without selection distortion, Table 9 summarizes 10 verified cases selected from "
        "results_enriched.csv (verified_qualitative_cases.json) using a documented protocol: the top-5 cases minimize "
        "per-response Euclidean distance d_i stratified across strategies and scenarios, while the bottom-5 cases provide "
        "representative coverage of the RAGAS sensor-citation penalty (F=0, CU ≈ 1), KB gap double failure (F=0, CU=0), "
        "sensor-induced prompt override, Strategy C double failure, and Strategy C retrieval miss only (F=1, CU=0). Table 10 "
        "presents abbreviated English translations of six Indonesian transcripts from those verified cases. Case S042 (Strategy A, "
        "T2) exemplifies the sensor-citation artifact: the assistant correctly identifies acidic pH 4.11 and achieves CU = 1.000, "
        "yet receives F = 0.000 because 4.11 and pakcoy symptoms are absent from the retrieved meter-calibration chunks. Conversely, "
        "paired contrast S035 (Strategy C, T4) achieves F = 1.000 with CU = 0.000 via general nitrogen/magnesium and pH monitoring "
        "advice. Finally, S048 (Strategy B, T1) shows sensor-induced prompt override: a Critical High pH sensor tag diverts a "
        "general T1 question on raising low pH into advice on lowering high pH (pH Down), collapsing both metrics to zero."
    )

    t8_qual = [
        ["ID", "St", "Scen", "Tp", "F", "CU", "Verified Diagnostic Summary"],
        ["S008", "A", "Nm", "T3", "0.923", "1.000", "Top: Lowest d_i (0.077); accurate nitrate/phosphate trend"],
        ["S057", "C", "Cr", "T1", "1.000", "0.867", "Top: Perfect F & lowest critical d_i (0.133); NFT flow"],
        ["S004", "A", "Nm", "T1", "0.833", "1.000", "Top: Best factual T1 in A (d_i=0.167); Doc 1 ref penalized"],
        ["S020", "B", "Nm", "T4", "0.778", "1.000", "Top: Lowest d_i in B (0.222); pakcoy TDS/EC grounded"],
        ["S023", "C", "Wn", "T1", "0.727", "0.950", "Top: Lowest d_i in warning (0.277); AB Mix deficiency"],
        ["S042", "A", "Cr", "T2", "0.000", "1.000", "Bottom: Sensor-citation penalty (F=0, CU=1.000) on pH 4.11"],
        ["S038", "A", "Wn", "T1", "0.000", "0.000", "Bottom: Double Failure (d_i=1.414); low-humidity KB gap"],
        ["S048", "B", "Cr", "T1", "0.000", "0.000", "Bottom: Double Failure; Critical High pH overrides T1"],
        ["S054", "C", "Cr", "T1", "0.000", "0.000", "Bottom: Double Failure; O2 query misses under dry NL"],
        ["S035", "C", "Wn", "T4", "1.000", "0.000", "Bottom: Retrieval Miss Only; generic N/Mg/pH supported"],
    ]
    add_styled_table(
        "Table 9. Verified Case Audits Across Evaluation Spectrum (Selected via Stratified Minimum-Distance and Failure-Mode Coverage Protocol)",
        t8_qual,
        [14.0, 10.0, 14.0, 10.0, 13.0, 13.0, 76.0],
        center_cols={0, 1, 2, 3, 4, 5},
        font_pt=8.0,
        full_width=True,
    )

    t9_walk = [
        ["ID/St/Tp", "Query (Abbreviated, Trans.)", "Response (Abbreviated, Trans.)", "F / CU"],
        ["S008 A T3", "Compare nitrate and phosphate trends between aquaponics and hydroponics.", "Nitrate rose wk 1-8 (11.98 to 19.16 mg/L aquaponics; 12.00 to 19.13 mg/L hydroponics); phosphate rose similarly.", "0.923 / 1.000"],
        ["S057 C T1", "How is the nutrient solution circulated in an NFT system?", "Continuously circulated along pipes/gullies via recirculation pump in a thin film contacting roots.", "1.000 / 0.867"],
        ["S042 A T2", "My pakcoy is wilting, yellowing, and roots are brown. What is going on?", "pH 4.11 is acidic (ideal 5.5-6.5), browning roots; TDS 1044 ppm is acceptable. (Sensor absent in KB.)", "0.000 / 1.000"],
        ["S035 C T4", "My lettuce growth slowed and leaf color changed slightly. Why?", "Check yellowing for N/Mg deficiency; monitor nutrients and water pH. (All 5 chunks [NOT RELEVANT].)", "1.000 / 0.000"],
        ["S038 A T1", "What is the impact of low humidity on leaf edges?", "Humidity 48% is low for NFT, drying edges; raise to 60-80%. (Retrieved root-zone tables only.)", "0.000 / 0.000"],
        ["S054 C T1", "What is the impact of oxygen deficiency in an NFT system?", "Low oxygen stresses roots, inhibits uptake, and raises fungal risk. (Dry-air NL diluted retrieval.)", "0.000 / 0.000"],
    ]
    add_styled_table(
        "Table 10. Concrete Qualitative Execution Walkthrough (Abbreviated, Translated from Indonesian)",
        t9_walk,
        [18.0, 48.0, 62.0, 22.0],
        center_cols={0, 3},
        font_pt=8.0,
        full_width=True,
    )

    add_h2("5.4. Threats to Validity and Limitations")
    add_body(
        "Several limitations qualify these findings and establish explicit scope boundaries. First, standard RAGAS Faithfulness "
        "was evaluated against KB chunks only; re-evaluating all 720 responses with chunks + sensor_block in retrieved_contexts "
        "requires re-invoking the gpt-oss:120b judge and was deferred, so our F_excl and F_credit bounds represent deterministic "
        "log-derived sensitivity brackets rather than live judge re-scores (and anomaly detection relies on deterministic domain "
        "lexicons rather than expert grading). Second, no completed blind human agronomic annotation (dual-annotator Cohen's "
        "kappa and judge-human correlation on our prepared 120-item stratified blind sheet) or multi-run judge/generator variance "
        "check (ICC or Krippendorff's alpha) was executed yet; conclusions rely on a single cross-family judge run. Third, the "
        "benchmark does not yet include a no-sensor baseline (Baseline-0), a deterministic NL template (C-template) to isolate "
        "format from auxiliary LLM errors, or a hybrid representation (D-hybrid, combining numerical value, status tag, and "
        "target range). Fourth, per-request runtime latency (median/P95 ms) and live API token billing were not logged during "
        "generation, while our post-hoc token audit relies on a conservative character/word estimator rather than model-specific "
        "BPE tokenization. Fifth, scenario allocation is non-crossed (N = 74 / 82 / 84), confounding scenario effects with "
        "question content, and individual strategy × scenario × type cells average ≈ 20 items (N = 60 per type). Sixth, "
        "telemetry relies on synthetic single-parameter deviation profiles for closed leafy-crop NFT systems rather than "
        "multi-parameter field deviations. Finally, Ollama Cloud defaults for num_ctx, quantization, and gpt-oss:120b reasoning "
        "effort were not explicitly pinned in API requests (though estimated judge token length did not correlate with F = 0), "
        "and gemma4:31b was shared across question synthesis, visual proxies, Strategy C rewriting, and generation."
    )

    # ================= 6. CONCLUSION AND FUTURE WORK =================
    add_h1("6. Conclusion and Future Work")
    add_body(
        "This study evaluated three IoT telemetry representation strategies, Strategy A (Raw), Strategy B (Rule-Based), and "
        "Strategy C (Natural Language), in an Indonesian RAG assistant for NFT hydroponics across 240 paired questions (720 responses). "
        "Paired non-parametric tests and forensic auditing establish three main conclusions. First, telemetry formatting inside the "
        "retrieval query and generator prompt produces a groundedness versus retrieval-drift trade-off: Strategy C attains the highest "
        "Faithfulness (median 0.342, 5.8% failure) but incurs retrieval drift (65.0% zero Context Utilization; 0.0046 "
        "top-5 Jaccard overlap with Strategy A), whereas Strategy A achieves the highest retrieval-context precision (median CU 0.700, 13.8% failure) "
        "while scoring lowest on Faithfulness (0.119, 26.7% failure). Second, standard RAGAS Faithfulness penalizes "
        "sensor-grounded responses when the injected sensor block is omitted from evaluated contexts (54.35% of Strategy A's "
        "unsupported claims reference sensor readings or parameters; crediting sensor claims yields an upper-bound median of 0.689 "
        "vs. 0.667 for B and 0.647 for C). Third, deterministic anomaly checks show that Strategy B achieves the highest joint "
        "parameter-and-direction accuracy on fault scenarios (90.36% vs. 83.13% for A and 78.31% for C) with fewer normal false "
        "alarms than Strategy A (6.76% vs. 14.86%), yet neither static strategy nor bare categorical tags resolves both "
        "retrieval-precision and groundedness constraints simultaneously."
    )
    add_body(
        "Future work should prioritize five concrete steps: (1) executing sensor-inclusive RAGAS re-evaluation (chunks + "
        "sensor_block) alongside stratified blind expert annotation and multi-run judge reliability checks; (2) adding "
        "Baseline-0 (no-sensor), deterministic C-template, and D-hybrid (value + status + normal range) ablations with "
        "deterministic parameter-deviation detection accuracy; (3) designing a query-aware router [22] that decouples clean "
        "technical queries from raw telemetry in retrieval while injecting structured hybrid telemetry into generation; "
        "(4) expanding the KB to cover Pythium root rot and multi-stress pathology; and (5) benchmarking end-to-end latency "
        "and token costs on live multi-parameter NFT sensor streams."
    )

    # ================= DATA AND CODE AVAILABILITY =================
    add_h1("Data and Code Availability")
    add_body(
        "An anonymized replication package containing the evaluation dataset (results_final.csv, SHA-256 856b0078...; "
        "results_enriched.csv, SHA-256 2aed23de...), statistical analysis routines, and RAG pipeline code is available for "
        "double-blind peer review at https://anonymous.4open.science/r/iot-rag-sensor-representation. Full SHA-256 checksums "
        "are listed in Appendix B."
    )

    # ================= REFERENCES =================
    add_h1("References")
    references = [
        "[1] H. T. Al Ghifary, M. S. Ma'ruf, A. M. Royyan, and Gunawan, \"Optimalisasi budidaya melon hidroponik melalui smart farming sistem NFT berbasis IoT untuk peningkatan produktivitas dan pemberdayaan mitra di Osaka99 Agro Farm, Pati Utara, Jawa Tengah,\" Jurnal Abdi Masyarakat Indonesia (JAMSI), vol. 5, no. 5, pp. 2319-2332, 2025, doi: 10.54082/jamsi.2096.",
        "[2] I. Agustian, B. I. Prayoga, H. Santosa, N. Daratha, and R. Faurina, \"NFT hydroponic control using Mamdani fuzzy inference system,\" Journal of Robotics and Control (JRC), vol. 3, no. 3, pp. 374-383, 2022, doi: 10.18196/jrc.v3i3.14714.",
        "[3] C. Sonneveld and W. Voogt, Plant Nutrition of Greenhouse Crops. Dordrecht: Springer, 2009, doi: 10.1007/978-90-481-2532-6.",
        "[4] H. M. Resh, Hydroponic Food Production: A Definitive Guidebook for the Advanced Home Gardener and the Commercial Hydroponic Grower, 8th ed. Boca Raton, FL: CRC Press, 2022.",
        "[5] L. Pamungkas, P. Rahardjo, and I. G. A. P. R. Agung, \"Rancang bangun sistem monitoring pada hidroponik NFT (Nutrient Film Technique) berbasis IoT,\" Jurnal SPEKTRUM, vol. 8, no. 2, pp. 9-15, 2021, doi: 10.24843/spektrum.2021.v08.i02.p2.",
        "[6] L. Pertiwi, R. Fevria, Vauzia, and A. Anhar, \"Application of pH and TDS sensors in NFT hydroponic systems to increase the growth quantity of pakcoy (Brassica rapa L.),\" Jurnal Biologi Tropis, vol. 25, no. 4a, pp. 104-111, 2025, doi: 10.29303/jbt.v25i4a.10418.",
        "[7] M. Fanuel et al., \"AgriRegion: Region-aware retrieval for high-fidelity agricultural advice,\" arXiv preprint arXiv:2512.10114, 2025, doi: 10.48550/arXiv.2512.10114.",
        "[8] B. Yang et al., \"AgriGPT: A large language model ecosystem for agriculture,\" arXiv preprint arXiv:2508.08632, 2025, doi: 10.48550/arXiv.2508.08632.",
        "[9] P. Sharma and S. Bhattarai, \"A review on retrieval-augmented generation: Architectures, research challenges, and emerging frontiers,\" Journal of Future Artificial Intelligence and Technologies, vol. 2, no. 4, pp. 616-628, 2026, doi: 10.62411/faith.3048-3719-297.",
        "[10] Z. Ji et al., \"Survey of hallucination in natural language generation,\" ACM Computing Surveys, vol. 55, no. 12, pp. 1-38, 2023, doi: 10.1145/3571730.",
        "[11] P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 33, 2020, pp. 9459-9474.",
        "[12] Y. Gao et al., \"Retrieval-augmented generation for large language models: A survey,\" arXiv preprint arXiv:2312.10997, 2023, doi: 10.48550/arXiv.2312.10997.",
        "[13] M. T. Hasan, A. A. Khan, M. Saari, V. Bankhele, and P. Abrahamsson, \"Towards AI evaluation in domain-specific RAG systems: The AgriHubi case study,\" in Proc. 49th MIPRO ICT and Electronics Convention (MIPRO), 2026, pp. 989-994, doi: 10.1109/MIPRO70003.2026.11591873.",
        "[14] T. An, Y. Zhou, H. Zou, and J. Yang, \"IoT-LLM: Enhancing real-world IoT task reasoning with large language models,\" arXiv preprint arXiv:2410.02429, 2024, doi: 10.48550/arXiv.2410.02429.",
        "[15] J. Chen et al., \"Grounding long-context reasoning with contextual normalization for retrieval-augmented generation,\" arXiv preprint arXiv:2510.13191, 2025, doi: 10.48550/arXiv.2510.13191.",
        "[16] Y. Sui, M. Zhou, M. Zhou, S. Han, and D. Zhang, \"Table meets LLM: Can large language models understand structured table data? A benchmark and empirical study,\" in Proc. 17th ACM WSDM, 2024, pp. 645-654, doi: 10.1145/3616855.3635752.",
        "[17] N. Gruver, M. Finzi, S. Qiu, and A. G. Wilson, \"Large language models are zero-shot time series forecasters,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 36, 2023, pp. 19622-19635, doi: 10.52202/075280-0861.",
        "[18] M. Sclar, Y. Choi, Y. Tsvetkov, and A. Suhr, \"Quantifying language models' sensitivity to spurious features in prompt design,\" in Proc. ICLR, 2024, arXiv:2310.11324.",
        "[19] S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, \"RAGAs: Automated evaluation of retrieval augmented generation,\" in Proc. 18th EACL System Demonstrations, 2024, pp. 150-158, doi: 10.18653/v1/2024.eacl-demo.16.",
        "[20] J. Saad-Falcon, O. Khattab, C. Potts, and M. Zaharia, \"ARES: An automated evaluation framework for retrieval-augmented generation systems,\" in Proc. NAACL-HLT, 2024, pp. 338-354, doi: 10.18653/v1/2024.naacl-long.20.",
        "[21] S. Roychowdhury et al., \"Evaluation of RAG metrics for question answering in the telecom domain,\" arXiv preprint arXiv:2407.12873, 2024, doi: 10.48550/arXiv.2407.12873.",
        "[22] S. Jeong, J. Baek, S. Cho, S. J. Hwang, and J. C. Park, \"Adaptive-RAG: Learning to adapt retrieval-augmented large language models through question complexity,\" in Proc. NAACL-HLT, 2024, pp. 7036-7050, doi: 10.18653/v1/2024.naacl-long.389.",
        "[23] H. Wu, N. Xie, X. Wang, J. Fan, Y. Li, and Z. Meng, \"Crop GraphRAG: pest and disease knowledge base Q&A system for sustainable crop protection,\" Frontiers in Plant Science, vol. 16, 2026, doi: 10.3389/fpls.2025.1696872.",
        "[24] H. Xu, L. Han, Q. Yang, M. Li, and M. Srivastava, \"Penetrative AI: Making LLMs comprehend the physical world,\" in Findings of ACL, 2024, pp. 7324-7341, doi: 10.18653/v1/2024.findings-acl.437.",
        "[25] B. Fatemi, J. Halcrow, and B. Perozzi, \"Talk like a graph: Encoding graphs for large language models,\" in Proc. ICLR, 2024, arXiv:2310.04560.",
        "[26] C. Cheerla, \"Advancing retrieval-augmented generation for structured enterprise and internal data,\" arXiv preprint arXiv:2507.12425, 2025, doi: 10.48550/arXiv.2507.12425.",
        "[27] N. F. Liu et al., \"Lost in the middle: How language models use long contexts,\" Transactions of the Association for Computational Linguistics (TACL), vol. 12, pp. 157-173, 2024, doi: 10.1162/tacl_a_00638.",
        "[28] G. Intepe, Y. Liang, and L. A. F. Park, \"Evaluating structural preprocessing in RAG for academic curriculum applications,\" in Data Science and Machine Learning (AusDM 2025), CCIS vol. 2765, Springer, 2026, pp. 486-500, doi: 10.1007/978-981-95-6786-7_33.",
        "[29] L. Zheng et al., \"Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena,\" in NeurIPS Datasets and Benchmarks Track, vol. 36, 2023, pp. 46595-46623.",
        "[30] A. Panickssery, S. R. Bowman, and S. Feng, \"LLM evaluators recognize and favor their own generations,\" in NeurIPS, vol. 37, 2024, pp. 68772-68802, doi: 10.52202/079017-2197.",
        "[31] Z. Nussbaum and B. Duderstadt, \"Training sparse mixture of experts text embedding models,\" arXiv preprint arXiv:2502.07972, 2025, doi: 10.48550/arXiv.2502.07972.",
        "[32] S. Filice et al., \"Generating diverse Q&A benchmarks for RAG evaluation with DataMorgana,\" arXiv preprint arXiv:2501.12789, 2025, doi: 10.48550/arXiv.2501.12789.",
        "[33] C. Fensore, K. D. Dhole, J. C. Ho, and E. Agichtein, \"Evaluating hybrid retrieval augmented generation using dynamic test sets: LiveRAG challenge,\" arXiv preprint arXiv:2506.22644, 2025, doi: 10.48550/arXiv.2506.22644.",
        "[34] S. Robertson and H. Zaragoza, \"The probabilistic relevance framework: BM25 and beyond,\" Foundations and Trends in Information Retrieval, vol. 3, no. 4, pp. 333-389, 2009, doi: 10.1561/1500000019.",
        "[35] G. V. Cormack, C. L. A. Clarke, and S. Büttcher, \"Reciprocal rank fusion outperforms Condorcet and individual rank learning methods,\" in Proc. 32nd ACM SIGIR, 2009, pp. 758-759, doi: 10.1145/1571941.1572114.",
        "[36] R. Nogueira and K. Cho, \"Passage re-ranking with BERT,\" arXiv preprint arXiv:1901.04085, 2019, doi: 10.48550/arXiv.1901.04085.",
        "[37] N. Reimers and I. Gurevych, \"Sentence-BERT: Sentence embeddings using Siamese BERT-networks,\" in Proc. EMNLP-IJCNLP, 2019, pp. 3982-3992, doi: 10.18653/v1/D19-1410.",
        "[38] D. S. Kerby, \"The simple difference formula: An approach to teaching nonparametric correlation,\" Comprehensive Psychology, vol. 3, art. 1, 2014, doi: 10.2466/11.IT.3.1.",
        "[39] J. O. Wobbrock, L. Findlater, D. Gergle, and J. J. Higgins, \"The aligned rank transform for nonparametric factorial analyses using only ANOVA procedures,\" in Proc. CHI, 2011, pp. 143-146, doi: 10.1145/1978942.1978963.",
    ]
    for ref in references:
        p_ref = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=0, sp_a=2, lsp=1.0)
        p_ref.paragraph_format.left_indent = Inches(0.25)
        p_ref.paragraph_format.first_line_indent = Inches(-0.25)
        add_runs_with_species_italics(p_ref, ref, size_pt=8)

    # ================= APPENDIX A =================
    add_h1("Appendix A. Actual Prompt Templates and Assembly")
    add_body(
        "To ensure full reproducibility, the exact prompt structures from rag_engine_v2.py and helpers.py are documented below."
    )
    add_h2("A.1. Generator System Prompt v2 (Indonesian)")
    add_body(
        "The generator (gemma4:31b, temperature = 0.1, top_p = 0.9, num_predict = 1024) switches between two Indonesian system "
        "prompts based on mean retrieval score (avg_score < 0.5 vs. >= 0.5). Both enforce mandatory Indonesian output (translating "
        "English context chunks), casual conversational tone (nih, ya, sih, tuh), no markdown formatting (*, **, _), no "
        "conversational filler openers, actionable troubleshooting, and prioritizing local Indonesian agronomic thresholds if "
        "source conflicts occur. When avg_score < 0.5, the prompt additionally instructs:"
    )
    add_mono(
        "Kamu adalah asisten ahli hidroponik NFT berbasis IoT. Jawab menggunakan konteks yang tersedia sebaik mungkin. "
        "Jika relevansi konteks rendah, awali jawaban dengan: \"Berdasarkan info yang ada: \" Jangan pernah menolak menjawab "
        "- selalu berikan info yang actionable. [...] CONFLICT RESOLUTION: Jika ada konflik threshold antara sumber Indonesia "
        "dan internasional, prioritaskan standar agronomis lokal Indonesia."
    )
    add_body(
        "(English summary: Act as an IoT-based NFT hydroponics expert; answer in natural conversational Indonesian using "
        "retrieved context, prefix low-relevance answers with \"Berdasarkan info yang ada: \", never refuse to answer, and "
        "prioritize Indonesian agronomic thresholds on conflicts.)"
    )

    add_h2("A.2. Final Prompt Assembly and Strategy Formats")
    add_body(
        "In step3_v2_generate_answers.py and rag_engine_v2.py, sensor_content is concatenated with the user question to form "
        "combined_query = f\"{sensor_content}\\n\\n{question}\" for retrieval, and also injected as Sensor Data: into the generator prompt:"
    )
    add_mono(
        "{current_system_prompt}\n\nSensor Data: {sensor_content}\n\n"
        "Context:\n[Document 1]\n{chunk_1} ...\n\nQuestion: {combined_query}\n\nAnswer:"
    )
    add_body("Strategy A (format_sensor_raw) formats sensor_content as:")
    add_mono(
        "Current sensor readings:\npH: {ph}\nTDS: {tds} ppm\n"
        "Water temp: {water_temp}°C\nAir temp: {air_temp}°C\nHumidity: {humidity}%"
    )
    add_body("Strategy B (to_rule_based) formats sensor_content as:")
    add_mono(
        "System status:\npH: {status_ph}\nTDS: {status_tds}\n"
        "Water temp: {status_water_temp}\nAir temp: {status_air_temp}\nHumidity: {status_humidity}"
    )
    add_body(
        "Strategy C (to_natural_language) calls gemma4:31b at temperature = 0.0 with the Rule-Based status block and strict "
        "rules prohibiting parameter names, numeric digits, and monitoring-report tone:"
    )
    add_mono(
        "Translate this rule-based status to natural description: [pH..Humidity statuses] ... "
        "Tulis 2-3 kalimat yang mendeskripsikan apa yang seseorang akan amati di ruang tanam ini sekarang. "
        "ATURAN KETAT: Deskripsikan tanda yang bisa diamati ... JANGAN sebutkan nama parameter (pH, TDS, EC, "
        "persentase kelembapan, angka suhu); JANGAN sebutkan nilai atau pengukuran numerik; Tulis dalam Bahasa Indonesia "
        "yang natural dan percakapan."
    )

    # ================= APPENDIX B =================
    add_h1("Appendix B. Descriptive Statistics and Artifact Integrity")
    add_body(
        "Table 11 provides complete parametric and non-parametric descriptive statistics per strategy × scenario cell, "
        "verifying exact consistency across all tables and figures. Evaluation used RAGAS v0.4.3 default prompts with "
        "gpt-oss:120b (JUDGE_LANGUAGE_GUARD system prompt) via Ollama Cloud (num_ctx and quantization at service defaults). "
        "Dataset integrity SHA-256 checksums from evaluation_summary.json and zero_cost_extensions.json: results_final.csv "
        "(856b00781ecb8a81ff91b3ff6affcdad397326346b479588eaa171af8f73bdcd, 720 rows), results_enriched.csv "
        "(2aed23de0834c6323507128f5fd772b37f866f5382d0a207cf6efb64661b0ea1, 720 rows), and sensor_dataset.json "
        "(30fc8f0fbf9b39c4ef5a55a1d6a7539935d646d129972d91a1d905fdb7708712, 60 profiles)."
    )

    t10_app = [
        ["Strat.", "Scen.", "Metric", "N", "Mean", "SD", "Med", "IQR", "%=0", "%<=0.1"],
        ["A", "Nm", "Faith.", "74", "0.280", "0.239", "0.231", "0.284", "10.8", "25.7"],
        ["A", "Wn", "Faith.", "82", "0.166", "0.208", "0.100", "0.267", "37.8", "51.2"],
        ["A", "Cr", "Faith.", "84", "0.165", "0.218", "0.080", "0.211", "29.8", "58.3"],
        ["A", "Nm", "CU", "74", "0.773", "0.255", "0.887", "0.415", "1.4", "1.4"],
        ["A", "Wn", "CU", "82", "0.542", "0.374", "0.517", "0.717", "19.5", "19.5"],
        ["A", "Cr", "CU", "84", "0.570", "0.351", "0.679", "0.554", "19.0", "19.0"],
        ["B", "Nm", "Faith.", "74", "0.398", "0.255", "0.354", "0.364", "4.1", "13.5"],
        ["B", "Wn", "Faith.", "82", "0.252", "0.237", "0.167", "0.378", "18.3", "36.6"],
        ["B", "Cr", "Faith.", "84", "0.222", "0.202", "0.167", "0.249", "15.5", "35.7"],
        ["B", "Nm", "CU", "74", "0.531", "0.308", "0.583", "0.352", "13.5", "13.5"],
        ["B", "Wn", "CU", "82", "0.334", "0.287", "0.250", "0.500", "28.0", "28.0"],
        ["B", "Cr", "CU", "84", "0.379", "0.317", "0.333", "0.300", "22.6", "22.6"],
        ["C", "Nm", "Faith.", "74", "0.428", "0.266", "0.359", "0.380", "5.4", "8.1"],
        ["C", "Wn", "Faith.", "82", "0.399", "0.266", "0.351", "0.381", "6.1", "17.1"],
        ["C", "Cr", "Faith.", "84", "0.376", "0.244", "0.308", "0.358", "6.0", "13.1"],
        ["C", "Nm", "CU", "74", "0.311", "0.429", "0.000", "0.839", "62.2", "62.2"],
        ["C", "Wn", "CU", "82", "0.209", "0.343", "0.000", "0.462", "69.5", "69.5"],
        ["C", "Cr", "CU", "84", "0.235", "0.355", "0.000", "0.379", "63.1", "63.1"],
    ]
    add_styled_table(
        "Table 11. Complete Descriptive Statistics per Strategy-by-Scenario Cell (N = 720 Total Rows)",
        t10_app,
        [15.0, 14.0, 18.0, 10.0, 15.5, 15.5, 15.5, 15.5, 15.0, 16.0],
        center_cols={0, 1, 3, 4, 5, 6, 7, 8, 9},
        font_pt=7.5,
        full_width=True,
    )

    # ================= HEADERS & FOOTERS (DOUBLE-BLIND) =================
    def set_header_paragraph(hdr, runs_data, align):
        hdr._element.clear()
        p = hdr.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        for text, bold, italic, size_pt in runs_data:
            r = p.add_run(text)
            format_run(r, size_pt=size_pt, bold=bold, italic=italic)
        return p

    def set_footer_page_number(ftr, size_pt=10):
        ftr._element.clear()
        p = ftr.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run()
        format_run(r, size_pt=size_pt)
        fld1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
        instr = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
        fld2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
        fld_t = parse_xml(r'<w:t %s>1</w:t>' % nsdecls('w'))
        fld3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
        r._r.append(fld1)
        r._r.append(instr)
        r._r.append(fld2)
        r._r.append(fld_t)
        r._r.append(fld3)
        return p

    doc.settings.odd_and_even_pages_header_footer = True
    s0 = doc.sections[0]
    s0.different_first_page_header_footer = True

    set_header_paragraph(
        s0.first_page_header,
        [
            ("Jurnal Ilmu Komputer dan Informasi (Journal of Computer Science and Information)\n", False, False, 9),
            ("xx/x (202x), xx-xx. DOI: http://dx.doi.org/10.21609/jiki.vxxix.xxx", False, False, 9)
        ],
        WD_ALIGN_PARAGRAPH.CENTER
    )
    set_header_paragraph(
        s0.even_page_header,
        [
            ("Jurnal Ilmu Komputer dan Informasi (Journal of Computer Science and Information), ", True, True, 9),
            ("volume xx,\nissue x, Month 202x", False, True, 9)
        ],
        WD_ALIGN_PARAGRAPH.LEFT
    )
    set_header_paragraph(
        s0.header,
        [
            ("Anonymous Author(s) (left blank for double-blind review), Sensor Representation Strategies for NFT Hydroponics RAG", False, True, 9)
        ],
        WD_ALIGN_PARAGRAPH.RIGHT
    )

    set_footer_page_number(s0.first_page_footer)
    set_footer_page_number(s0.even_page_footer)
    set_footer_page_number(s0.footer)

    for sec_idx, sec in enumerate(doc.sections[1:], start=1):
        if sec_idx == 1:
            set_section_cols(sec, 2)
        sec.different_first_page_header_footer = True
        sec.first_page_header.is_linked_to_previous = True
        sec.even_page_header.is_linked_to_previous = True
        sec.header.is_linked_to_previous = True
        sec.first_page_footer.is_linked_to_previous = True
        sec.even_page_footer.is_linked_to_previous = True
        sec.footer.is_linked_to_previous = True

    # Strip all identifying document core properties for double-blind review
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.core_properties.comments = ""
    doc.core_properties.title = ""
    doc.core_properties.subject = ""
    doc.core_properties.keywords = ""

    doc.save(output_path)
    print(f"Successfully generated {output_path} with {len(doc.paragraphs)} paragraphs.")


if __name__ == "__main__":
    main()
