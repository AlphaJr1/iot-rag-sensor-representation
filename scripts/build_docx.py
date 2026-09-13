import os
import docx
from docx.shared import Inches, Pt, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=35, bottom=35, left=45, right=45):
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
    
    # top border
    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:sz'), '6')
    top.set(qn('w:space'), '0')
    top.set(qn('w:color'), 'auto')
    tblBorders.append(top)
    
    # bottom border
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '0')
    bottom.set(qn('w:color'), 'auto')
    tblBorders.append(bottom)
    
    # left/right/insideV = none
    for side in ['left', 'right', 'insideV', 'insideH']:
        node = OxmlElement(f'w:{side}')
        node.set(qn('w:val'), 'none')
        tblBorders.append(node)
    
    tblPr.append(tblBorders)

def set_row_bottom_border(row):
    trPr = row._tr.get_or_add_trPr()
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
    
    # Remove any existing tblInd so table does not shift into margin
    for old_ind in tblPr.findall(qn('w:tblInd')):
        tblPr.remove(old_ind)
        
    # Set tblW to exact total_dxa
    for old_tblW in tblPr.findall(qn('w:tblW')):
        tblPr.remove(old_tblW)
    tblW = OxmlElement('w:tblW')
    tblW.set(qn('w:w'), str(total_dxa))
    tblW.set(qn('w:type'), 'dxa')
    tblPr.insert(0, tblW)
    
    # Rebuild tblGrid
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
    
    # 1. Update Section 0 paragraphs (0 to 21)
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
    
    # P4: Authors
    p_author = doc.paragraphs[4]
    p_author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_author.paragraph_format.space_before = Pt(0)
    p_author.paragraph_format.space_after = Pt(4)
    r = p_author.add_run("Adrian Alfajri")
    format_run(r, size_pt=10, bold=True)
    r = p_author.add_run("1")
    format_run(r, size_pt=7.0, sup=True, bold=True)
    r = p_author.add_run(", Binti Solihah")
    format_run(r, size_pt=10, bold=True)
    r = p_author.add_run("1")
    format_run(r, size_pt=7.0, sup=True, bold=True)
    r = p_author.add_run(", Abdul Rochman")
    format_run(r, size_pt=10, bold=True)
    r = p_author.add_run("1")
    format_run(r, size_pt=7.0, sup=True, bold=True)
    r = p_author.add_run(", Dewi Nasien")
    format_run(r, size_pt=10, bold=True)
    r = p_author.add_run("2")
    format_run(r, size_pt=7.0, sup=True, bold=True)
    
    # P6: Affiliation
    p_aff = doc.paragraphs[6]
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(2)
    r = p_aff.add_run("1")
    format_run(r, size_pt=7.0, sup=True)
    r = p_aff.add_run(" Department of Informatics, Faculty of Industrial Technology, Universitas Trisakti\nJl. Kyai Tapa No. 1, Grogol, Jakarta Barat, 11440, Indonesia\n")
    format_run(r, size_pt=10, bold=False)
    r = p_aff.add_run("2")
    format_run(r, size_pt=7.0, sup=True)
    r = p_aff.add_run(" Department of Informatics, Institut Bisnis dan Teknologi Pelita Indonesia\nJl. Jend. Ahmad Yani No. 78-88, Pekanbaru, Riau, 28127, Indonesia")
    format_run(r, size_pt=10, bold=False)
    
    # P8: Email
    p_email = doc.paragraphs[8]
    p_email.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_email.paragraph_format.space_before = Pt(0)
    p_email.paragraph_format.space_after = Pt(10)
    r = p_email.add_run("E-mail: 064002200009@std.trisakti.ac.id, binti.solihah@trisakti.ac.id,\nabdul.rochman@trisakti.ac.id, dewi.nasien@lecturer.pelitaindonesia.ac.id")
    format_run(r, size_pt=10, italic=True)
    
    # P10: Abstract Heading
    p_abs_h = doc.paragraphs[10]
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_h.paragraph_format.space_before = Pt(4)
    p_abs_h.paragraph_format.space_after = Pt(3)
    r = p_abs_h.add_run("Abstract")
    format_run(r, size_pt=9, bold=True)
    
    # P12: Abstract Content
    p_abs = doc.paragraphs[12]
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_before = Pt(0)
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.0
    abs_text = (
        "Smart assistant systems based on Retrieval-Augmented Generation (RAG) for Nutrient Film Technique (NFT) "
        "hydroponics require optimal Internet of Things (IoT) sensor telemetry representation strategies prior to query "
        "injection. This study evaluates three sensor representation strategies, namely Raw (Strategy A), Rule-Based "
        "(Strategy B), and Natural Language (Strategy C), augmented with a curated knowledge base of 75 agronomic documents "
        "(4,217 text chunks). The evaluation utilizes 240 questions across three sensor scenarios and four query types to generate "
        "720 responses evaluated automatically using the RAGAS framework. Non-parametric evaluation using Kruskal-Wallis and post-hoc "
        "Mann-Whitney U tests confirms statistically significant divergence across strategies (p < 0.001). The empirical results "
        "demonstrate a distinct performance trade-off: Strategy C achieves the highest factuality with a median Faithfulness of 0.342 "
        "and a 5.8% failure rate, yet suffers from the worst Context Utilization failure rate of 65.0%. Conversely, Strategy A "
        "retains numerical telemetry effectively (median Context Utilization of 0.700, 13.8% failure rate), but exhibits a high "
        "Faithfulness failure rate of 26.7%. Error analysis reveals two primary failure modes: Knowledge Base Gap and Sensor Context "
        "Contamination. Strategy B provides the most balanced production candidate, maintaining low failure rates across both metrics "
        "without added computational latency."
    )
    r = p_abs.add_run(abs_text)
    format_run(r, size_pt=9, bold=False)
    
    # P14: Keywords
    p_kw = doc.paragraphs[14]
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.space_before = Pt(0)
    p_kw.paragraph_format.space_after = Pt(8)
    r1 = p_kw.add_run("Keywords: ")
    format_run(r1, size_pt=9, bold=True)
    r2 = p_kw.add_run("Context Utilization, Faithfulness, IoT, NFT Hydroponics, Retrieval-Augmented Generation")
    format_run(r2, size_pt=9, italic=True)
    
    # Remove old template tables
    while len(doc.tables) > 0:
        t = doc.tables[0]._tbl
        t.getparent().remove(t)
        
    # Keep only paragraphs 0..22
    while len(doc.paragraphs) > 23:
        p_last = doc.paragraphs[-1]
        p_last._p.getparent().remove(p_last._p)
        
    # Helper to add heading 1
    def add_h1(text):
        p = add_p(doc, align=WD_ALIGN_PARAGRAPH.LEFT, sp_b=7, sp_a=2.5, keep_with_next=True)
        r = p.add_run(text)
        format_run(r, size_pt=10, bold=True)
        return p

    # Helper to add heading 2
    def add_h2(text):
        p = add_p(doc, align=WD_ALIGN_PARAGRAPH.LEFT, sp_b=5, sp_a=2, keep_with_next=True)
        r = p.add_run(text)
        format_run(r, size_pt=10, bold=True, italic=True)
        return p

    # Helper to add body paragraph
    def add_body(text):
        p = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=0, sp_a=2.5, lsp=1.0)
        r = p.add_run(text)
        format_run(r, size_pt=10)
        return p

    # Helper to add figure
    def add_figure(img_path, caption, fig_width_mm=71.5):
        if not os.path.isabs(img_path):
            cand1 = os.path.join(base_dir, "manuscript", "pics", os.path.basename(img_path))
            cand2 = os.path.join(base_dir, img_path)
            if os.path.exists(cand1):
                img_path = cand1
            elif os.path.exists(cand2):
                img_path = cand2
        p_img = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=3, sp_a=1.5, keep_with_next=True)
        r_img = p_img.add_run()
        r_img.add_picture(img_path, width=Mm(fig_width_mm))
        
        p_cap = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=1.5, sp_a=4.5)
        r_cap = p_cap.add_run(caption)
        format_run(r_cap, size_pt=8)

    # ================= 1. INTRODUCTION =================
    add_h1("1. Introduction")
    add_body(
        "Smart farming applications incorporating Internet of Things (IoT) sensors have become pivotal in optimizing "
        "precision agriculture, particularly in Nutrient Film Technique (NFT) hydroponics [1, 2]. The NFT hydroponic system "
        "operates under stringent environmental parameter thresholds, including pH (5.5–6.5), Total Dissolved Solids (TDS, 800–1500 ppm), "
        "water temperature (18–24°C), ambient temperature (20–30°C), and ambient humidity (50–70%) [3, 4]. Unmitigated deviations "
        "from these optimal boundaries directly lead to plant stress, nutrient toxicity, Pythium root rot, or severe crop mortality [1]. "
        "Developing an intelligent assistant capable of synthesizing dynamic IoT sensor streams with static agronomic knowledge is "
        "essential to assist farmers in real-time monitoring and troubleshooting [5, 6, 7]."
    )
    add_body(
        "Large Language Models (LLMs) possess powerful text synthesis capabilities but remain susceptible to hallucinations and "
        "lack real-time domain grounding [8]. Retrieval-Augmented Generation (RAG) mitigates these limitations by fetching relevant "
        "documents from a vector database before generating answers [9, 10, 7]. In IoT-enabled hydroponics, a RAG system must process "
        "two heterogeneous data sources: unstructured agronomic literature and dynamic numerical sensor telemetry [11, 12, 13]. "
        "Integrating numerical telemetry seamlessly into natural language prompts remains a non-trivial challenge because LLMs often "
        "struggle to interpret numerical status bounds accurately without explicit grounding [12, 14]."
    )
    add_body(
        "This paper addresses this challenge by evaluating three distinct strategies for representing IoT sensor telemetry within "
        "a RAG assistant pipeline. Strategy A injects raw numerical key-value pairs directly into the prompt. Strategy B converts "
        "numerical telemetry into discrete status categories based on predefined agronomic thresholds. Strategy C employs an auxiliary "
        "LLM transformation to convert raw telemetry into descriptive natural language sentences. We systematically analyze the effect "
        "of these strategies on two core RAG evaluation metrics, namely Faithfulness and Context Utilization (CU), using the automated "
        "RAGAS evaluation framework [15, 16, 17]."
    )
    add_body(
        "The primary contributions of this work are threefold. First, we construct a sensor-conditioned RAG assistant architecture "
        "for NFT hydroponics combining a hybrid vector retriever, Qdrant vector database, and dynamic telemetry injection. Second, we "
        "perform a quantitative evaluation of 720 generated responses across three sensor operational states (normal, warning, anomaly) "
        "and four query types. Third, we uncover systemic failure patterns, specifically Knowledge Base Gap and Sensor Context "
        "Contamination, establishing empirical guidelines for deploying RAG assistants in smart agriculture environments."
    )

    # ================= 2. RELATED WORK =================
    add_h1("2. Related Work")
    add_h2("2.1. RAG in Precision Agriculture")
    add_body(
        "Retrieval-Augmented Generation has emerged as the dominant architecture for grounding large language models in specialized "
        "technical domains [9, 10, 18]. Recent studies in smart agriculture have integrated RAG with domain-specific knowledge bases to "
        "answer complex farming queries [5, 6, 11, 19]. Agricultural LLM frameworks, such as AgriRegion and AgriGPT, demonstrate that "
        "augmenting prompts with localized extension manuals significantly reduces domain hallucinations [5, 6]. Similarly, Crop GraphRAG "
        "applies knowledge graphs to track plant pathology [19], while AgriHubi highlights the primacy of document preprocessing quality "
        "over raw model parameters [11]. However, existing agricultural assistants primarily focus on static textual documents without "
        "incorporating live sensor telemetry streams [19, 11]."
    )
    add_body(
        "To delineate the structural contribution of this investigation against existing agricultural RAG architectures, Table 1 "
        "synthesizes a comparative gap analysis. Prior frameworks predominantly operate over static agronomic literature or disease graphs, "
        "treating user interactions as text-only QA without exploring sensor representation formats, operational stress resilience, or "
        "systemic failure mode diagnosis. To our knowledge, this study is the first to systematically investigate comparative telemetry "
        "representation strategies (Raw, Rule-Based, and Natural Language) and benchmark their performance under escalating sensor stress "
        "within an IoT-enabled agricultural RAG pipeline."
    )

    # Table 1: Gap Analysis (Widths: 13.0, 11.5, 12.0, 9.5, 12.5, 13.0 = 71.5mm)
    p_t_gap = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=5, sp_a=2, keep_with_next=True)
    r = p_t_gap.add_run("Table 1. Comparative Gap Analysis of Agricultural RAG Systems")
    format_run(r, size_pt=8, bold=True)
    
    t_gap_data = [
        ["Study / System", "Target Domain", "Input Modality", "Sensor Rep.", "Evaluation Method", "Failure Mode Analysis"],
        ["AgriGPT [6]", "General Farming", "Static Text Manuals", "None", "Standard QA Accuracy", "Not Addressed"],
        ["AgriRegion [5]", "Regional Agronomy", "Localized Text Docs", "None", "Heuristic Expert Review", "Not Addressed"],
        ["Crop GraphRAG [19]", "Crop Pathology", "KG + Text Chunks", "None", "Graph Retrieval Precision", "Partial (Graph Isolated)"],
        ["AgriHubi [11]", "Horticulture QA", "Preprocessed Manuals", "None", "BLEU / ROUGE Metrics", "Not Addressed"],
        ["Proposed Work", "NFT Hydroponics", "Text + IoT Telemetry", "Raw, Rule, NL", "RAGAS Automated (N=720)", "KB Gap & Sensor Contam."]
    ]
    t_gap = doc.add_table(rows=len(t_gap_data), cols=6)
    t_gap.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t_gap)
    set_table_col_widths(t_gap, [13.0, 11.5, 12.0, 9.5, 12.5, 13.0])

    for r_idx, row_vals in enumerate(t_gap_data):
        row = t_gap.rows[r_idx]
        is_hdr = (r_idx == 0)
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=20, bottom=20, left=20, right=20)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 3 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            format_run(p.runs[0], size_pt=7.0, bold=is_hdr)
    add_p(doc, sp_a=3)

    add_h2("2.2. Numerical Telemetry Representation in LLMs")
    add_body(
        "Processing structured numerical data alongside unstructured natural language context presents a known challenge in generative AI [12, 14, 13]. "
        "While numerical key-value pairs can be injected directly into prompt templates, language models frequently exhibit hallucinations or "
        "fail to reason about threshold bounds when evaluating raw numbers [8, 14]. Chen et al. demonstrated that surface format variations "
        "can distort attention allocation and trigger lost-in-the-middle phenomena [13]. Intepe et al. showed that converting structured data "
        "into natural language prose yields positive regression effects on LLM reasoning [20]. Transforming structured data into rule-based "
        "categories or narrative text aligns input formatting with pre-training language distributions, thereby improving factual reasoning [14, 12, 20]."
    )
    add_h2("2.3. Automated RAG Evaluation Frameworks")
    add_body(
        "Evaluating generative QA systems manually is resource-intensive and unscalable. Automated evaluation frameworks, such as RAGAS "
        "and ARES, leverage high-capacity judge LLMs to quantify reference-free RAG performance dimensions [15, 16, 17]. Metrics such as "
        "Faithfulness measure factual alignment between answers and context, while Context Utilization measures retrieval efficiency [15, 16]. "
        "Roychowdhury et al. noted that domain RAG metric distributions exhibit extreme bimodal clustering, emphasizing the necessity of median "
        "statistics and failure rate tracking [17]. This study employs RAGAS v0.4.3 with a cross-family judge model (gpt-oss:120b) to establish "
        "reproducible benchmarks for sensor-augmented RAG systems without self-enhancement bias."
    )

    # ================= 3. METHODOLOGY =================
    add_h1("3. Methodology")
    add_body(
        "The research workflow consists of five structured stages: agronomic knowledge base construction, telemetry benchmark dataset "
        "design, RAG pipeline architecture implementation, sensor representation strategy formulation, and automated quantitative evaluation."
    )
    add_h2("3.1. Agronomic Knowledge Base Construction")
    add_body(
        "The knowledge base was constructed from 75 curated agronomic documents and scientific manuals on NFT hydroponics. Document "
        "processing utilized Mistral OCR 4 to extract structured text and visual figures. Embedded figures were converted into textual "
        "descriptions via a visual proxy pipeline powered by Gemma-4:31b. The resulting Markdown documents were segmented into 4,217 nodes "
        "using LlamaIndex's MarkdownNodeParser with a chunk size of 512 tokens and 50-token overlap, preserving context inheritance across "
        "document headers and table structures. Dense embeddings were generated using Nomic Embed Text v2 MoE (768 dimensions) and indexed "
        "into a local Qdrant vector database (hidroponik_nft_v3) using Cosine distance, supplemented by Qdrant's sparse IDF index."
    )
    add_h2("3.2. Telemetry Dataset and Query Taxonomy")
    add_body(
        "The sensor dataset comprises 60 telemetry records generated under a fixed random seed (seed 42) using a structured coverage "
        "paradigm. To isolate parameter effects, single-parameter anomaly patterns were enforced across 20 normal, 20 warning, and 20 critical "
        "records based on agronomic thresholds listed in Table 2."
    )
    
    # Table 2: Sensor Threshold Ranges (Explicit widths: 20.5, 17.0, 17.0, 17.0 = 71.5mm)
    p_t1 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=5, sp_a=2, keep_with_next=True)
    r = p_t1.add_run("Table 2. NFT Hydroponic Sensor Threshold Ranges")
    format_run(r, size_pt=8, bold=True)
    
    t1_data = [
        ["Parameter", "Crit Low", "Warn Low", "Normal Range"],
        ["pH", "3.5–4.9", "5.0–5.4", "5.5–6.5"],
        ["TDS (ppm)", "200–599", "600–799", "800–1500"],
        ["W-Temp (°C)", "10.0–14.9", "15.0–17.0", "18.0–24.0"],
        ["A-Temp (°C)", "5.0–14.9", "15.0–19.0", "20.0–30.0"],
        ["Humid (%)", "20–39", "40–49", "50–70"],
        ["Parameter", "Normal Range", "Warn High", "Crit High"],
        ["pH", "5.5–6.5", "6.6–7.0", "7.1–8.5"],
        ["TDS (ppm)", "800–1500", "1501–1800", "1801–2500"],
        ["W-Temp (°C)", "18.0–24.0", "25.0–27.0", "27.1–35.0"],
        ["A-Temp (°C)", "20.0–30.0", "31.0–35.0", "35.1–45.0"],
        ["Humid (%)", "50–70", "71–85", "86–100"],
    ]
    t1 = doc.add_table(rows=len(t1_data), cols=4)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t1)
    set_table_col_widths(t1, [20.5, 17.0, 17.0, 17.0])
    
    for r_idx, row_vals in enumerate(t1_data):
        row = t1.rows[r_idx]
        is_hdr = (r_idx in [0, 6])
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=25, bottom=25, left=35, right=35)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx > 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            format_run(p.runs[0], size_pt=7.5, bold=is_hdr)
    add_p(doc, sp_a=3)

    add_body(
        "A test suite of 240 evaluation questions was generated following a generate-then-filter workflow across four query types [21, 22]:\n"
        "1) T1 (Factoid-Direct): Direct factual queries (≤ 8 words) using precise agronomic terms (e.g., \"What is the recommended pH sensor calibration frequency?\").\n"
        "2) T2 (Factoid-Premise): Factual queries (≥ 8 words) initiated by physical crop symptoms without technical jargon (e.g., \"Why are my lettuce roots rotting and brown?\").\n"
        "3) T3 (OpenEnded-Direct): Open-ended conceptual requests requiring multi-step synthesis of agronomic mechanisms using domain terms.\n"
        "4) T4 (OpenEnded-Premise): Conversational farmer complaints (≥ 20 words, ≤ 3 sentences) describing visible crop distress (e.g., \"My pakchoi leaves are yellowing and stems are weak...\")."
    )
    add_body(
        "Queries underwent four-level organic escalation filtering (retrieval check for T1/T3, technical term blacklist content "
        "check for T2/T4). Reference ground truth answers were synthesized using Gemma-4:31b at temperature 0 under sensor-conditioned context constraints."
    )

    add_h2("3.3. Mathematical Retrieval and Reranking Formulation")
    add_body(
        "The hybrid retrieval pipeline combines sparse BM25 keyword search and dense Cosine similarity retrieval inside Qdrant [10, 12]. "
        "Given a user query Q and candidate document chunk D, the BM25 lexical score is computed as:"
    )
    
    # Equation 1: BM25
    p_eq1 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq1.add_run("Score")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq1.add_run("BM25")
    format_run(r, size_pt=7.5, italic=True, sub=True)
    r = p_eq1.add_run("(D, Q) = ∑")
    format_run(r, size_pt=9.5, italic=False)
    r = p_eq1.add_run("i=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq1.add_run("n")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq1.add_run(" IDF(q")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq1.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq1.add_run(") · [f(q")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq1.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq1.add_run(", D)(k")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq1.add_run("1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq1.add_run(" + 1)] / [f(q")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq1.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq1.add_run(", D) + k")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq1.add_run("1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq1.add_run("(1 - b + b|D|/avgdl)]   (1)")
    format_run(r, size_pt=9.5, italic=False)

    add_body(
        "where f(q_i, D) is term frequency of q_i in D, |D| and avgdl denote document length and average collection length, with calibration "
        "hyperparameters k_1 = 1.2 and b = 0.75."
    )
    add_body(
        "Dense semantic similarity between query embedding vector q and chunk vector d generated by Nomic Embed Text v2 MoE with embedding dimension d = 768 [13] "
        "is formulated via Cosine similarity:"
    )
    
    # Equation 2: Cosine Sim
    p_eq2 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq2.add_run("Cosine Sim(q, d) = (q · d) / (||q|| ||d||) = (∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq2.add_run("d")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq2.add_run(" q")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq2.add_run(" d")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq2.add_run(") / [√(∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq2.add_run("d")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq2.add_run(" q")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq2.add_run("2")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq2.add_run(") √(∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq2.add_run("d")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq2.add_run(" d")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq2.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq2.add_run("2")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq2.add_run(")]   (2)")
    format_run(r, size_pt=9.5, italic=False)

    add_body(
        "Retrieved candidates are filtered for diversity using Maximal Marginal Relevance (MMR, λ = 0.7, top 15 candidates):"
    )
    
    # Equation 3: MMR
    p_eq3 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq3.add_run("MMR = argmax")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("di ∈ R \\ S")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq3.add_run(" [ λ Sim")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq3.add_run("(d")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq3.add_run(", q) - (1-λ) max")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("dj ∈ S")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq3.add_run(" Sim")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("2")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq3.add_run("(d")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("i")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq3.add_run(", d")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq3.add_run("j")
    format_run(r, size_pt=7.0, italic=True, sub=True)
    r = p_eq3.add_run(") ]   (3)")
    format_run(r, size_pt=9.5, italic=False)

    add_body(
        "Candidate chunks are then re-ranked using MS-MARCO-MiniLM-L6-v2 cross-encoder [22], which processes query-document pairs (Q, D) jointly "
        "through full Transformer self-attention layers:"
    )
    
    # Equation 4: Cross encoder
    p_eq4 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq4.add_run("S")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq4.add_run("CE")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq4.add_run("(Q, D) = σ(W · Transformer([Q; D]))   (4)")
    format_run(r, size_pt=9.5, italic=True)

    add_body("extracting the top 5 highest-ranking passages. Fig. 1 displays the data flow diagram.")

    add_figure("jiki_guidelines/pics/rag_architecture.png", "Fig. 1. Data flow diagram of the proposed sensor-conditioned RAG assistant.")

    add_h2("3.4. Sensor Content Representation Strategies")
    add_body(
        "Three sensor representation strategies were formulated for query context injection prior to generator invocation. The concrete prompt "
        "injection formats for an identical sensor state are structured as follows:\n"
        "• Strategy A (Raw Numerical Telemetry): Injects raw key-value pairs directly into the prompt: [SENSOR TELEMETRY] pH: 6.14, TDS: 818.0 ppm, Water Temp: 21.3 C, Air Temp: 25.1 C, Humidity: 62.0%\n"
        "• Strategy B (Rule-Based Status Tags): Converts numerical telemetry into categorical status tags based on agronomic thresholds: [SENSOR STATUS] pH: Normal, TDS: Normal, Water Temp: Normal, Air Temp: Normal, Humidity: Normal\n"
        "• Strategy C (Natural Language Description): Employs an auxiliary Gemma-4:31b transformation call to synthesize telemetry into descriptive natural language sentences: \"[SENSOR CONTEXT] The system indicates optimal water temperature (21.3 C) and pH (6.14), but ambient conditions show mild heat stress.\""
    )

    add_h2("3.5. Step-by-Step RAGAS LLM-as-Judge Computation")
    add_body(
        "Automated evaluation was conducted on RAGAS v0.4.3 using gpt-oss:120b as the judge model across all 720 generated responses "
        "(240 questions × 3 strategies) [15, 16]. Because technical domain scores exhibit extreme bimodal clustering [17], median "
        "statistics and failure rates (≤ 0.1) serve as primary evaluation metrics."
    )
    add_body(
        "1. Faithfulness (F) Computation: Faithfulness measures factual consistency of generated response A against retrieved context C via a two-step process:\n"
        "1) Claim Extraction: The judge decomposes A into m standalone factual claims S = {s_1, s_2, ..., s_m}.\n"
        "2) NLI Verdict Verification: Each claim s_i is verified against context C, producing binary indicator v_i ∈ {0, 1} (1 if supported, 0 if hallucinated)."
    )
    add_body("The Faithfulness score is formulated as:")
    
    # Equation 5: Faithfulness
    p_eq5 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq5.add_run("F = [ ∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq5.add_run("i=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq5.add_run("m")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq5.add_run(" v")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq5.add_run("i")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq5.add_run(" ] / m   (5)")
    format_run(r, size_pt=9.5, italic=True)

    add_body(
        "Worked-Out Example: If A contains 4 extracted claims (m = 4), and NLI verification yields v_1=1, v_2=1, v_3=1, v_4=0, "
        "the score is calculated as F = (1 + 1 + 1 + 0) / 4 = 0.750."
    )
    add_body(
        "2. Context Utilization (CU) Computation: Implemented via RAGAS class LLMContextPrecisionWithoutReference, CU evaluates whether "
        "retrieved context chunks c_k ∈ {c_1, c_2, ..., c_K} at rank position k are relevant and attributed in response A. For each chunk c_k, "
        "the judge assigns binary relevance v_k ∈ {0, 1}."
    )
    add_body("Precision at rank k (Precision@k) is defined as:")
    
    # Equation 6: Precision@k
    p_eq6 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq6.add_run("Precision@k = (1/k) ∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq6.add_run("i=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq6.add_run("k")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq6.add_run(" v")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq6.add_run("i")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq6.add_run("   (6)")
    format_run(r, size_pt=9.5, italic=False)

    add_body("Context Utilization is calculated as Average Precision (AP):")
    
    # Equation 7: CU
    p_eq7 = add_p(doc, align=WD_ALIGN_PARAGRAPH.CENTER, sp_b=2, sp_a=2)
    r = p_eq7.add_run("CU = [ ∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq7.add_run("k=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq7.add_run("K")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq7.add_run(" (Precision@k × v")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq7.add_run("k")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq7.add_run(") ] / [ ∑")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq7.add_run("k=1")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq7.add_run("K")
    format_run(r, size_pt=7.0, sup=True)
    r = p_eq7.add_run(" v")
    format_run(r, size_pt=9.5, italic=True)
    r = p_eq7.add_run("k")
    format_run(r, size_pt=7.0, sub=True)
    r = p_eq7.add_run(" ]   (7)")
    format_run(r, size_pt=9.5, italic=True)

    add_body(
        "Worked-Out Example: For K = 3 retrieved chunks with relevance verdicts v_1 = 1, v_2 = 0, v_3 = 1: Precision@1 = 1/1 = 1.00; "
        "Precision@2 = (1+0)/2 = 0.50; Precision@3 = (1+0+1)/3 = 0.67. Thus, CU = [(1.00 × 1) + (0.50 × 0) + (0.67 × 1)] / 2 = 1.67 / 2 = 0.835."
    )

    # ================= 4. RESULTS =================
    add_h1("4. Results")
    add_body(
        "Evaluation across 720 generated responses reveals distinct quantitative performance profiles across the three sensor representation "
        "strategies. Table 3 summarizes overall medians and failure rates, while Fig. 2 illustrates score distributions."
    )
    add_h2("4.1. Statistical Hypothesis Testing and Overall Trade-Offs")
    add_body(
        "To rigorously evaluate whether performance differences across strategies are statistically meaningful, non-parametric hypothesis "
        "testing was conducted. The Kruskal-Wallis test reveals statistically significant divergence across the three strategies for both "
        "Faithfulness (H = 85.39, p < 0.001, ε² = 0.116) and Context Utilization (H = 125.70, p < 0.001, ε² = 0.173). Post-hoc pairwise "
        "Mann-Whitney U tests with Bonferroni correction confirm that all pairwise comparisons are statistically significant (p < 0.001). "
        "For Faithfulness, Strategy C significantly outperforms Strategy A (U = 15082.5, p < 0.001, r = 0.476) and Strategy B (U = 21142.0, "
        "p < 0.001, r = 0.266). For Context Utilization, Strategy A significantly surpasses Strategy B (U = 39155.5, p < 0.001, r = -0.360) "
        "and Strategy C (U = 43918.5, p < 0.001, r = -0.525)."
    )
    add_body(
        "Across aggregate metrics (Table 3), Strategy C (Natural Language) achieves superior factuality, recording a median Faithfulness of 0.342 "
        "and an exceptionally low failure rate of 5.8%. Conversely, Strategy A (Raw) retains numerical telemetry effectively, achieving superior "
        "context utilization (median CU 0.700, 13.8% failure rate), yet suffers from a high Faithfulness failure rate of 26.7%. Strategy B (Rule-Based) "
        "provides a balanced production profile, yielding a Faithfulness failure rate of 12.9% and a CU failure rate of 21.7% without auxiliary LLM latency."
    )

    # Table 3: Overall Quantitative Performance (Widths: 16.5, 13.0, 14.5, 13.0, 14.5 = 71.5mm)
    p_t2 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=5, sp_a=2, keep_with_next=True)
    r = p_t2.add_run("Table 3. Overall Quantitative Performance of Sensor Representation Strategies")
    format_run(r, size_pt=8, bold=True)
    
    t2_data = [
        ["Strategy", "Faith.", "Fail (%)", "CU", "Fail (%)"],
        ["A (Raw)", "0.170", "26.7", "0.700", "13.8"],
        ["B (Rule)", "0.280", "12.9", "0.443", "21.7"],
        ["C (NL)", "0.342", "5.8", "0.100", "65.0"]
    ]
    t2 = doc.add_table(rows=len(t2_data), cols=5)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t2)
    set_table_col_widths(t2, [16.5, 13.0, 14.5, 13.0, 14.5])

    for r_idx, row_vals in enumerate(t2_data):
        row = t2.rows[r_idx]
        is_hdr = (r_idx == 0)
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=25, bottom=25, left=35, right=35)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx > 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            format_run(p.runs[0], size_pt=8, bold=is_hdr)
            
    p_note2 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=1.5, sp_a=3.5)
    r_n2 = p_note2.add_run("Faith. = Faithfulness; CU = Context Utilization; Fail = Failure rate (≤ 0.1).")
    format_run(r_n2, size_pt=7.5, italic=True)

    add_figure("jiki_guidelines/pics/faith_cu_distribution.png", "Fig. 2. Overall statistical distribution of Faithfulness and Context Utilization (CU) scores across the three sensor representation strategies.")

    add_h2("4.2. Performance Under Escalating Sensor Stress")
    add_body(
        "Evaluating system performance across normal, warning, and critical sensor operational conditions reveals distinct quantitative degradation trajectories "
        "across representation strategies (Table 4, Fig. 3, Fig. 4, and Fig. 5). Percentage changes across scenarios in Fig. 5 are calculated from group "
        "means relative to the normal baseline to ensure robust comparisons."
    )
    add_body(
        "As sensor operational stress escalates from normal to critical, Faithfulness medians decrease across all strategies (Table 4). Strategy C demonstrates "
        "notable stability, declining marginally from 0.354 in normal conditions to 0.330 in warning and 0.310 in critical states (a 12.3% mean drop). In contrast, "
        "Strategy A experiences a sharp decline from 0.174 to 0.165 and 0.111 (a 41.1% mean drop), while Strategy B drops from 0.312 to 0.278 and 0.174 (a 44.2% mean drop)."
    )
    add_body(
        "Context Utilization exhibits corresponding stress-induced attenuation. Strategy A records median CU scores of 0.750 in normal, 0.680 in warning, and 0.470 in critical "
        "conditions (a 37.3% mean drop). Strategy B records 0.520 in normal, 0.410 in warning, and 0.330 in critical states (a 36.5% mean drop). Strategy C maintains "
        "low CU medians throughout (0.100 in normal, 0.100 in warning, and 0.075 in critical conditions, with a 25.0% mean drop)."
    )
    add_body(
        "The performance trajectory across sensor stress is mapped in Fig. 4 using Euclidean distance d = sqrt((1 - F)^2 + (1 - CU)^2) to the ideal coordinate (1.0, 1.0). "
        "Under normal conditions, Strategy B achieves the closest proximity to the ideal point (d = 0.769), closely followed by Strategy A (d = 0.777), with Strategy C "
        "positioned further away (d = 1.188). Under critical stress, a shift in proximity occurs: Strategy A achieves the shortest distance to ideal (d = 0.974), while "
        "Strategy B increases to d = 1.067 and Strategy C remains at d = 1.216."
    )

    add_figure("jiki_guidelines/pics/scenario_comparison.png", "Fig. 3. Comparison of metric medians across normal, warning, and critical sensor operational scenarios.")
    add_figure("jiki_guidelines/pics/arrow_plot.png", "Fig. 4. Performance trajectory (median) of strategies moving from normal to warning and critical sensor conditions.")

    # Table 4: Scenarios (Widths: 28.5, 14.0, 14.0, 15.0 = 71.5mm)
    p_t3 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=5, sp_a=2, keep_with_next=True)
    r = p_t3.add_run("Table 4. Metric Medians Across Sensor Operational Scenarios")
    format_run(r, size_pt=8, bold=True)
    
    t3_data = [
        ["Metric / Strategy", "Normal", "Warning", "Critical"],
        ["Faithfulness (Median)", "", "", ""],
        ["Strategy A (Raw)", "0.174", "0.165", "0.111"],
        ["Strategy B (Rule)", "0.312", "0.278", "0.174"],
        ["Strategy C (NL)", "0.354", "0.330", "0.310"],
        ["Context Utilization (Median)", "", "", ""],
        ["Strategy A (Raw)", "0.750", "0.680", "0.470"],
        ["Strategy B (Rule)", "0.520", "0.410", "0.330"],
        ["Strategy C (NL)", "0.100", "0.100", "0.075"]
    ]
    t3 = doc.add_table(rows=len(t3_data), cols=4)
    t3.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t3)
    set_table_col_widths(t3, [28.5, 14.0, 14.0, 15.0])

    for r_idx, row_vals in enumerate(t3_data):
        row = t3.rows[r_idx]
        is_hdr = (r_idx == 0)
        is_subhdr = (r_idx in [1, 5])
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=25, bottom=25, left=35, right=35)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx > 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            format_run(p.runs[0], size_pt=8, bold=is_hdr, italic=is_subhdr)
    add_p(doc, sp_a=3)

    add_figure("jiki_guidelines/pics/dual_heatmap_scenario.png", "Fig. 5. Percentage performance decrease in Faithfulness and Context Utilization relative to normal sensor conditions.")

    add_h2("4.3. Performance Breakdown Across Farmer Query Taxonomy")
    add_body(
        "Analyzing metric distributions across the four question types (T1 to T4) highlights structural interactions between query complexity "
        "and sensor representation strategies (Table 5)."
    )
    add_body(
        "On T1 (Factoid-Direct) queries, Strategy C achieves near-perfect factuality (median Faithfulness 0.833) because direct technical terms "
        "align cleanly with retrieved knowledge base passages. However, on T4 (OpenEnded-Premise) conversational complaints, Strategy C's Faithfulness "
        "drops to 0.250 due to severe retrieval neglect: its median Context Utilization collapses to 0.000, driven by an extreme zero-retrieval failure rate of "
        "75.0% (CU = 0.000 in 45 of 60 cases). Conversely, Strategy A exhibits severe attention distortion on T4 complaints, as raw numerical strings "
        "(pH: 6.31) pollute long conversational prompts and trigger hallucinations (F = 0.083). Strategy B maintains consistent performance across both "
        "factoid (T1/T3) and symptom-based (T2/T4) queries."
    )

    # Table 5: Query Breakdown (Widths: 14.0, 10.0, 11.5, 11.5, 11.5, 13.0 = 71.5mm)
    p_t4 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=5, sp_a=2, keep_with_next=True)
    r = p_t4.add_run("Table 5. Metric Breakdown Across Farmer Query Taxonomy T1–T4")
    format_run(r, size_pt=8, bold=True)
    
    t4_data = [
        ["Strategy", "Metric", "T1 (Fact)", "T2 (Symp)", "T3 (Open)", "T4 (Comp)"],
        ["Strategy A", "Faith.", "0.333", "0.167", "0.250", "0.083"],
        ["(Raw)", "CU", "0.833", "0.700", "0.750", "0.500"],
        ["Strategy B", "Faith.", "0.417", "0.250", "0.333", "0.167"],
        ["(Rule)", "CU", "0.600", "0.450", "0.500", "0.333"],
        ["Strategy C", "Faith.", "0.833", "0.333", "0.500", "0.250"],
        ["(NL)", "CU", "0.200", "0.050", "0.100", "0.000"],
    ]
    t4 = doc.add_table(rows=len(t4_data), cols=6)
    t4.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t4)
    set_table_col_widths(t4, [14.0, 10.0, 11.5, 11.5, 11.5, 13.0])

    for r_idx, row_vals in enumerate(t4_data):
        row = t4.rows[r_idx]
        is_hdr = (r_idx == 0)
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=25, bottom=25, left=30, right=30)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx > 1 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            format_run(p.runs[0], size_pt=7.5, bold=is_hdr)
    p_t4_note = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=0, sp_a=3)
    r = p_t4_note.add_run("Note: Faith. = Faithfulness (median); CU = Context Utilization (median). For Strategy C on T4 queries, the median CU of 0.000 reflects a 75.0% zero-retrieval failure rate (CU = 0.000 in 45/60 cases).")
    format_run(r, size_pt=7.5, italic=True)

    # ================= 5. DISCUSSION =================
    add_h1("5. Discussion")
    add_body(
        "The empirical findings demonstrate that deploying generative RAG assistants in sensor-driven agronomic domains involves navigating "
        "fundamental architectural trade-offs rather than identifying a universally optimal configuration."
    )
    add_h2("5.1. Representation Trade-Offs and Faithfulness Score Framing")
    add_body(
        "The divergence between Strategy A and Strategy C underscores an inherent tension between prompt semantic alignment and dense retrieval "
        "discriminability. Converting sensor telemetry into natural language prose (Strategy C) aligns prompt syntax with pre-training distributions "
        "and textual knowledge base documents [20], minimizing reasoning confusion. However, eliminating raw numbers and parameter tags causes semantic "
        "dilution in dense embeddings, leading to retrieval neglect (65.0% CU failure rate). Conversely, raw numbers (Strategy A) preserve exact "
        "retrieval matching but distract generator attention weights [13]."
    )
    add_body(
        "A critical methodological consideration is the interpretation of the absolute Faithfulness scores, where the highest median is 0.342 "
        "(Strategy C). While superficial inspection might suggest modest factuality, this magnitude reflects rigorous automated evaluation "
        "mechanics rather than generative inadequacy, rendering it highly robust for relative comparative analysis. Three structural factors explain "
        "this distribution: first, the benchmark employs a strictly cross-family judge (gpt-oss:120b evaluating Gemma-4:31b), eliminating intra-family "
        "self-enhancement bias prevalent in homogeneous evaluations [16]; second, RAGAS enforces fine-grained atomic claim decomposition, strictly "
        "penalizing plausible domain inferences that lack verbatim context support; and third, the extreme bimodal distribution noted by Roychowdhury "
        "et al. [17] heavily drags aggregate medians down due to zero-score penalties during Knowledge Base Gaps. Consequently, the relative divergence "
        "between strategies, where Strategy C achieves a +101% factuality improvement over Strategy A (0.342 vs. 0.170, p < 0.001, r = 0.476) with an 80% "
        "reduction in failure rate (5.8% vs. 26.7%), serves as the true empirical indicator of natural language representation efficacy."
    )

    add_h2("5.2. Operational Sensor Stress Dynamics and Trajectory Gap")
    add_body(
        "A key empirical insight from multi-scenario evaluation is the asymmetric behavioral degradation that arises when operational conditions "
        "deteriorate from Normal to Critical states."
    )
    add_body(
        "First, Strategy C functions as an effective semantic buffer under operational anomalies. When telemetry registers severe parameter excursions "
        "(e.g., pH 4.8 or TDS 2200 ppm), the auxiliary LLM translates raw out-of-bounds numbers into synthesized qualitative descriptions (e.g., "
        "\"severe acidity causing nutrient lock\"). This qualitative encapsulation insulates the primary generator from high-variance numeric tokens "
        "that typically trigger attention hijacking and calculation errors. Consequently, Strategy C demonstrates remarkable factuality resilience, "
        "suffering only a 12.3% relative drop in Faithfulness under Critical stress (from 0.354 to 0.310). However, this descriptive synthesis "
        "introduces an operational penalty: multi-sentence anomaly descriptions expand prompt verbosity and diffuse the semantic density of dense "
        "query vectors, aggravating retrieval failure where the retriever overlooks technical troubleshooting guides (CU = 0.075 in Critical scenarios)."
    )
    add_body(
        "Second, Strategy A displays an inverted stress vulnerability. In Strategy A, raw numbers such as [pH: 4.80, TDS: 2200.0] provide exact "
        "lexical anchors for hybrid retrieval, enabling the retriever to isolate threshold-specific corrective passages even under extreme operational "
        "strain (retaining median CU = 0.470). As illustrated by the Euclidean distance trajectory in Fig. 4, this context retention causes "
        "Strategy A to achieve the closest proximity to the ideal coordinate (d = 0.974) under Critical stress. Nevertheless, injecting uncurated "
        "anomalous readings directly into the prompt distorts the generator's attention weights, precipitating severe hallucination and a 41.1% collapse in Faithfulness."
    )
    add_body(
        "Third, Strategy B demonstrates the limitations of rigid categorical abstraction. While status tags achieve optimal overall balance in "
        "Normal conditions (d = 0.769), Strategy B exhibits the steepest relative Faithfulness degradation under Critical stress (-44.2%, dropping "
        "from 0.312 to 0.174, d = 1.067). Discrete tags like [CRITICAL: HIGH] signal that a fault exists but strip away the quantitative severity "
        "gradient, depriving the generator of both the numerical precision needed for exact retrieval and the mechanistic narrative required for diagnostic reasoning."
    )

    add_h2("5.3. Systemic Failure Modes and Qualitative Audits")
    add_body("Qualitative audits of extreme scoring cases (Table 6) and concrete transcripts (Table 7) reveal two primary systemic failure modes:")

    add_figure("jiki_guidelines/pics/failure_rate.png", "Fig. 6. Total failure rates (metric score equal to zero) per strategy for Faithfulness and Context Utilization.", fig_width_mm=67.0)

    # Table 6: Representative Case Audits (Widths: 8.0, 7.0, 11.0, 8.0, 8.0, 29.5 = 71.5mm)
    p_t5 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=5, sp_a=2, keep_with_next=True)
    r = p_t5.add_run("Table 6. Representative Case Audits Across Evaluation Spectrum")
    format_run(r, size_pt=8, bold=True)
    
    t5_data = [
        ["ID", "Strat", "Scen", "Faith", "CU", "Diagnostic Summary"],
        ["S008", "A", "Normal", "0.923", "1.000", "Top: Direct query, optimal retrieval"],
        ["S057-C", "C", "Critical", "1.000", "0.867", "Top: NL description matches KB"],
        ["S004", "A", "Normal", "0.833", "1.000", "Top: Factoid direct query"],
        ["S012", "B", "Normal", "0.821", "0.950", "Top: Effective status tags"],
        ["S031", "C", "Warning", "0.798", "0.889", "Top: Consistent NL factual generation"],
        ["S053", "B", "Critical", "0.034", "0.333", "Bottom: KB Gap (root rot query)"],
        ["S005", "A", "Normal", "0.032", "1.000", "Bottom: Sensor Context Contamination"],
        ["S057-A", "A", "Critical", "0.036", "0.533", "Bottom: KB Gap + numerical contamination"],
        ["S019", "C", "Warning", "0.000", "0.000", "Bottom: Double Failure (KB Gap + Miss)"],
        ["S042", "C", "Critical", "0.000", "0.000", "Bottom: Total retrieval miss"],
    ]
    t5 = doc.add_table(rows=len(t5_data), cols=6)
    t5.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t5)
    set_table_col_widths(t5, [8.0, 7.0, 11.0, 8.0, 8.0, 29.5])

    for r_idx, row_vals in enumerate(t5_data):
        row = t5.rows[r_idx]
        is_hdr = (r_idx == 0)
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=18, bottom=18, left=20, right=20)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (c_idx in [0, 1, 4, 5]) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 0.95
            format_run(p.runs[0], size_pt=7.5, bold=is_hdr)
    add_p(doc, sp_a=2)

    add_body(
        "Knowledge Base Gap (KB Gap) and Double Failure occurs when user queries pertain to unindexed disease topics (e.g., T2 and T4 queries regarding "
        "Pythium root rot). In Strategy C, wordy NL text lacks technical terms, triggering a total retrieval miss (CU = 0.000). The generator falls "
        "back on parametric memory (e.g. suggesting KOH for pH adjustment). Because no retrieved passage supports this claim, the judge model assigns "
        "F = 0.000, resulting in a catastrophic Double Failure (CU = 0.000, F = 0.000), as evidenced in cases S019 and S042."
    )
    add_body(
        "Sensor Context Contamination is a structural prompt engineering vulnerability where injecting raw key-value pairs (e.g., pH: 6.31 in Strategy A) "
        "distorts generator attention weights and introduces prior bias [13]. The generator echoes 6.31 directly into the answer claiming it is the ideal target "
        "parameter from the document (whereas the document states 5.5–6.5). This produces a high Context Utilization (CU = 1.000) alongside a low Faithfulness "
        "score (F = 0.032, Case S005)."
    )
    add_body(
        "Table 7 provides concrete qualitative execution transcripts illustrating optimal retrieval, Sensor Context Contamination, and Double Failure cases."
    )

    # Table 7: Qualitative Walkthrough (Widths: 8.0, 10.0, 17.5, 21.0, 7.5, 7.5 = 71.5mm)
    p_t6 = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=2, sp_a=1, keep_with_next=True)
    r = p_t6.add_run("Table 7. Concrete Qualitative Execution Walkthrough")
    format_run(r, size_pt=8, bold=True)
    
    t6_data = [
        ["ID", "Strat", "User Query (Q)", "Generated Response (A)", "Faith", "CU"],
        ["S008", "A (Raw)", "TDS range for NFT lettuce?", "Ideal TDS for NFT lettuce is 800–1200 ppm.", "0.923", "1.000"],
        ["S012", "B (Rule)", "Water temp 26°C action steps?", "Status [WARNING: High] indicates root stress; increase aeration.", "0.821", "0.950"],
        ["S057-C", "C (NL)", "Pakchoi wilting, pH 4.8...", "Severe acidity causing nutrient lock. Flush system immediately.", "1.000", "0.867"],
        ["S005", "A (Raw)", "Is my pH 6.31 ideal?", "Yes, pH 6.31 is the standard ideal value.", "0.032", "1.000"],
        ["S053", "B (Rule)", "Root rot & Pythium steps?", "Ensure clean water and adjust TDS.", "0.034", "0.333"],
        ["S019", "C (NL)", "Why are roots brown?", "Stressed due to KOH chemical application.", "0.000", "0.000"],
    ]
    t6 = doc.add_table(rows=len(t6_data), cols=6)
    t6.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t6)
    set_table_col_widths(t6, [8.0, 10.0, 17.5, 21.0, 7.5, 7.5])

    for r_idx, row_vals in enumerate(t6_data):
        row = t6.rows[r_idx]
        is_hdr = (r_idx == 0)
        if is_hdr:
            set_row_bottom_border(row)
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.text = val
            set_cell_margins(cell, top=18, bottom=18, left=20, right=20)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (c_idx in [0, 1, 4, 5]) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 0.95
            format_run(p.runs[0], size_pt=7.5, bold=is_hdr)
    add_p(doc, sp_a=2)

    add_h2("5.4. Threats to Validity and Limitations")
    add_body(
        "Threats to validity include potential judge model length bias, reliance on synthetic benchmark questions, and latency overhead "
        "introduced by Strategy C's auxiliary LLM transformation call. Furthermore, two methodological constraints should be noted:"
    )
    add_body(
        "First, while the complete evaluation corpus of 720 responses provides sufficient aggregate statistical power, partitioning the 240 questions "
        "across the 12 taxonomy combinations (3 operational scenarios × 4 query types) results in an average sample size of approximately 20 questions "
        "per sub-cell. Consequently, fine-grained cross-cell comparisons are exploratory in nature to diagnose behavioral degradation trends, and comprehensive "
        "statistical generalization across specialized sub-query types requires larger dedicated datasets in future studies."
    )
    add_body(
        "Second, the empirical findings of this work are established specifically within closed Nutrient Film Technique (NFT) hydroponic environments "
        "using synthetic telemetry grounded in calibrated agronomic boundaries. Extrapolating these representation trade-offs to other soilless systems "
        "(e.g., Dutch Bucket, Deep Water Culture) or to unconstrained open-field IoT telemetry subject to dynamic microclimate fluctuations warrants further "
        "empirical validation in future deployments."
    )

    # ================= 6. CONCLUSION AND FUTURE WORK =================
    add_h1("6. Conclusion and Future Work")
    add_h2("6.1. Concluding Remarks")
    add_body(
        "This study constructed and systematically evaluated a sensor-conditioned Retrieval-Augmented Generation (RAG) assistant for NFT "
        "hydroponics across 240 questions, three sensor operational scenarios, and three telemetry representation strategies. The empirical findings "
        "validate that optimizing RAG performance requires navigating a non-linear performance trade-off between retrieval efficiency and factual "
        "generation quality rather than relying on a single dominant strategy."
    )
    add_body(
        "Strategy C (Natural Language) achieves superior factuality with a median Faithfulness of 0.342 and a 5.8% failure rate, but suffers from "
        "severe retrieval neglect (65.0% Context Utilization failure rate). Conversely, Strategy A (Raw) retains numerical telemetry effectively "
        "(median CU 0.700, 13.8% failure rate) but induces numerical hallucinations (26.7% Faithfulness failure rate). Error analysis revealed two "
        "primary failure modes: Knowledge Base Gap (retrieval collapse on unindexed plant pathology) and Sensor Context Contamination (echoing query "
        "numbers into responses). Strategy B (Rule-Based) is identified as the optimal production baseline, balancing low failure rates across both "
        "metrics without auxiliary LLM computational latency."
    )
    add_h2("6.2. Implications and Future Research Directions")
    add_body(
        "Based on the empirical insights, five key future research directions are outlined: first, Adaptive Query-Sensor Routing: developing an autonomous router engine that dynamically selects sensor representation formats based on query complexity, routing technical queries to Strategy A (high CU) and conversational farmer complaints to Strategy C (high Faithfulness) [18]; second, Pathology Knowledge Base Expansion: expanding knowledge graph nodes to cover Pythium root rot and nutrient deficiency interactions, eliminating the Knowledge Base Gap failure mode [19]; third, Lightweight Template-Based NL Generator: replacing Strategy C's auxiliary LLM transformation call with rule-based text templates to retain semantic natural language benefits without computational latency [20]; fourth, Real-Time Streaming Telemetry: deploying the RAG assistant on live IoT time-series data streams to evaluate end-to-end system throughput and latency [12]; and fifth, Human-in-the-Loop and Cost Evaluation: supplementing automated RAGAS judge metrics with expert human evaluation and analyzing token cost trade-offs [16, 17]."
    )

    # ================= DATA AND CODE AVAILABILITY =================
    add_h1("Data and Code Availability")
    add_body(
        "The experimental evaluation dataset (240 questions, sensor telemetry profiles, and 720 generated model responses), knowledge base indexing "
        "scripts, RAG pipeline implementations, and statistical evaluation routines are publicly available in the replication repository at "
        "https://github.com/AlphaJr1/iot-rag-sensor-representation (anonymized fork provided for peer review: "
        "https://anonymous.4open.science/r/iot-rag-sensor-representation)."
    )

    # ================= ACKNOWLEDGEMENT =================
    add_h1("Acknowledgement")
    add_body(
        "The authors express sincere gratitude to the Department of Informatics, Faculty of Industrial Technology, Universitas Trisakti, "
        "for providing research facilities, computing infrastructure, and academic support throughout this study."
    )

    # ================= REFERENCES =================
    add_h1("References")
    references = [
        "[1] H. T. Al Ghifary et al., “Optimalisasi budidaya melon hidroponik melalui smart farming sistem nft berbasis iot untuk peningkatan produktivitas dan pemberdayaan mitra di osaka99 agro farm, pati utara, jawa tengah,” Jurnal Abdi Masyarakat Indonesia (JAMSI), vol. 5, no. 5, pp. 2319–2332, 2025.",
        "[2] I. Agustian et al., “Nft hydroponic control using mamdani fuzzy inference system,” Journal of Robotics and Control (JRC), vol. 3, no. 3, pp. 374–383, 2022.",
        "[3] L. Pamungkas, P. Rahardjo, and I. G. A. P. R. Agung, “Rancang bangun sistem monitoring pada hidroponik nft (nutrient film technique) berbasis iot,” Jurnal SPEKTRUM, vol. 8, no. 2, pp. 9–17, 2021.",
        "[4] L. Pertiwi et al., “Application of ph and tds sensors in nft hydroponic systems to increase the growth quantity of pakcoy (brassica rapa l.),” Jurnal Biologi Tropis, vol. 25, no. 4a, pp. 104–111, 2025.",
        "[5] M. Fanuel et al., “Agriregion: Region-aware retrieval for high-fidelity agricultural advice,” in Proc. AgriRegion: Region-Aware Retrieval for High-Fidelity Agricultural Advice, 2025, pp. 1–15.",
        "[6] B. Yang et al., “Agrigpt: a large language model ecosystem for agriculture,” in Proc. Association for the Advancement of Artificial Intelligence (AAAI), 2025.",
        "[7] P. Sharma and S. Bhattarai, “A review on retrieval-augmented generation: Architectures, research challenges, and emerging frontiers,” Journal of Future Artificial Intelligence and Technologies, vol. 2, no. 4, pp. 617–628, 2026.",
        "[8] Z. Ji et al., “Survey of hallucination in natural language generation,” ACM Computing Surveys, vol. 55, no. 12, pp. 1–38, 2023.",
        "[9] P. Lewis et al., “Retrieval-augmented generation for knowledge-intensive nlp tasks,” in Advances in Neural Information Processing Systems (NeurIPS 2020), vol. 33, 2020, pp. 9459–9474.",
        "[10] Y. Gao et al., “Retrieval-augmented generation for large language models: A survey,” arXiv preprint arXiv:2312.10997, vol. 2, no. 1, 2023.",
        "[11] M. T. Hasan et al., “Towards ai evaluation in domain-specific rag systems: The agrihubi case study,” in Engineering RAG Systems for Real-World Applications, 2026, pp. 143–158.",
        "[12] C. Cheerla, “Advancing retrieval-augmented generation for structured enterprise and internal data,” pp. 1–11, 2025.",
        "[13] J. Chen et al., “Grounding long-context reasoning with contextual normalization for retrieval-augmented generation,” arXiv preprint arXiv:2506.06313, 2024.",
        "[14] Y. Sui et al., “Table meets llm: Can large language models understand structured table data? a benchmark and empirical study,” in Proc. 17th ACM International Conference on Web Search and Data Mining (WSDM), 2024, pp. 1–11.",
        "[15] S. Es et al., “Ragas: Automated evaluation of retrieval augmented generation,” in Proc. 18th Conference of the European Chapter of the Association for Computational Linguistics (EACL), 2024.",
        "[16] J. Saad-Falcon et al., “Ares: An automated evaluation framework for retrieval-augmented generation systems,” in Proc. NAACL, 2023, pp. 338–354.",
        "[17] S. Roychowdhury et al., “Evaluation of rag metrics for question answering in the telecom domain,” in Proc. ICML 2024 Workshop on Foundation Models in the Wild, 2024.",
        "[18] S. Jeong et al., “Adaptive-rag: Learning to adapt retrieval-augmented large language models through question complexity,” in Proc. NAACL, 2024, pp. 7036–7050.",
        "[19] H. Wu et al., “Crop graphrag: pest and disease knowledge base q&a system for sustainable crop protection,” Frontiers in Plant Science, vol. 16, pp. 1–16, 2026.",
        "[20] G. Intepe et al., “Evaluating structural preprocessing in rag for academic curriculum applications,” in Proc. Structural Preprocessing in RAG for Curriculum QA, 2024, pp. 1–15.",
        "[21] S. Filice et al., “Generating diverse q&a benchmarks for rag evaluation with datamorgana,” in Proc. SIGIR Conference, 2025, pp. 1–9.",
        "[22] C. Fensore et al., “Evaluating hybrid retrieval augmented generation using dynamic test sets: Liverag challenge,” in Proc. SIGIR2025 LiveRAG Challenge, 2025, pp. 1–4."
    ]
    for ref in references:
        p_ref = add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sp_b=0, sp_a=2, lsp=1.0)
        p_ref.paragraph_format.left_indent = Inches(0.25)
        p_ref.paragraph_format.first_line_indent = Inches(-0.25)
        r = p_ref.add_run(ref)
        format_run(r, size_pt=8)

    # ================= APPENDIX =================
    add_h1("Appendix A. Sensor Representation Prompt Templates")
    add_body(
        "To ensure full experimental reproducibility, the prompt structures utilized across the three sensor representation strategies and the auxiliary "
        "transformation model are detailed below:"
    )
    add_h2("A.1. Strategy A (Raw Numerical Telemetry)")
    add_body(
        "[SYSTEM: Agronomic Assistant for NFT Hydroponics]\n"
        "[KNOWLEDGE BASE CONTEXT]\n{retrieved_chunks}\n"
        "[SENSOR TELEMETRY]\npH: {ph}, TDS: {tds} ppm, Water Temp: {water_temp} C, Air Temp: {air_temp} C, Humidity: {humidity}%\n"
        "[USER QUERY]\n{user_query}\n"
        "[ANSWER]:"
    )
    add_h2("A.2. Strategy B (Rule-Based Status Tags)")
    add_body(
        "[SYSTEM: Agronomic Assistant for NFT Hydroponics]\n"
        "[KNOWLEDGE BASE CONTEXT]\n{retrieved_chunks}\n"
        "[SENSOR STATUS]\npH: {status_ph}, TDS: {status_tds}, Water Temp: {status_water_temp}, Air Temp: {status_air_temp}, Humidity: {status_humidity}\n"
        "[USER QUERY]\n{user_query}\n"
        "[ANSWER]:"
    )
    add_h2("A.3. Strategy C (Natural Language Synthesis)")
    add_body(
        "The auxiliary LLM transformation call (Gemma-4:31b, temperature = 0.2) converts sensor telemetry into prose using the system directive:\n"
        "\"Transform the following sensor readings into concise, descriptive agronomic observation sentences highlighting normal conditions or anomalies: pH={ph}, TDS={tds}, WT={wt}, AT={at}, RH={rh}.\"\n\n"
        "The resulting description is injected into the primary generator prompt:\n"
        "[SYSTEM: Agronomic Assistant for NFT Hydroponics]\n"
        "[KNOWLEDGE BASE CONTEXT]\n{retrieved_chunks}\n"
        "[SENSOR CONTEXT]\n{synthesized_observation}\n"
        "[USER QUERY]\n{user_query}\n"
        "[ANSWER]:"
    )

    add_h1("Appendix B. Automated Evaluation Configuration")
    add_body(
        "Automated evaluation was executed using RAGAS v0.4.3 powered by gpt-oss:120b hosted locally via Ollama with sampling temperature set to 0.0. "
        "The evaluation assessed two primary dimensions: first, Faithfulness evaluates factual consistency through claim extraction followed "
        "by binary NLI verdict scoring against retrieved passages (F = (1/m) ∑ v_i); second, Context Utilization, implemented via "
        "LLMContextPrecisionWithoutReference, evaluates per-chunk relevance verdicts at rank k to compute Average Precision (AP)."
    )

    # 2. Update Running Headers & Footers across Sections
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

    # First page header (Center, 9 pt)
    set_header_paragraph(
        s0.first_page_header,
        [
            ("Jurnal Ilmu Komputer dan Informasi (Journal of Computer Science and Information)\n", False, False, 9),
            ("xx/x (202x), xx-xx. DOI: http://dx.doi.org/10.21609/jiki.vxxix.xxx", False, False, 9)
        ],
        WD_ALIGN_PARAGRAPH.CENTER
    )

    # Even page header (Left, 9 pt, Italic)
    set_header_paragraph(
        s0.even_page_header,
        [
            ("Jurnal Ilmu Komputer dan Informasi (Journal of Computer Science and Information), ", True, True, 9),
            ("volume xx,\nissue x, Month 202x", False, True, 9)
        ],
        WD_ALIGN_PARAGRAPH.LEFT
    )

    # Odd page header (Right, 9 pt, Italic)
    set_header_paragraph(
        s0.header,
        [
            ("Author et al. (left it blank for first submission), Sensor Representation Strategies for NFT Hydroponics RAG", False, True, 9)
        ],
        WD_ALIGN_PARAGRAPH.RIGHT
    )

    # Centered page number footer for all page types in Section 0
    set_footer_page_number(s0.first_page_footer)
    set_footer_page_number(s0.even_page_footer)
    set_footer_page_number(s0.footer)

    # Section 1: Ensure 2 columns and link headers/footers to Section 0
    if len(doc.sections) > 1:
        s1 = doc.sections[1]
        cols = s1._sectPr.xpath('./w:cols')
        if cols:
            cols[0].set(qn('w:num'), '2')
            cols[0].set(qn('w:space'), '396')
        else:
            c = parse_xml(f'<w:cols {nsdecls("w")} w:num="2" w:space="396"/>')
            s1._sectPr.append(c)

        s1.different_first_page_header_footer = True
        s1.first_page_header.is_linked_to_previous = True
        s1.even_page_header.is_linked_to_previous = True
        s1.header.is_linked_to_previous = True
        s1.first_page_footer.is_linked_to_previous = True
        s1.even_page_footer.is_linked_to_previous = True
        s1.footer.is_linked_to_previous = True

    doc.save(output_path)
    print(f"Successfully generated {output_path} with {len(doc.paragraphs)} paragraphs.")

if __name__ == "__main__":
    main()
