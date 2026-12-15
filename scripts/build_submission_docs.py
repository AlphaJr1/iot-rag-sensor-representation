import os
import re
import subprocess
from pathlib import Path
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "manuscript" / "output"


def format_run(run, font_name="Times New Roman", size_pt=10, bold=False, italic=False, color=None):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rPr.append(rFonts)


def add_inline_runs(p, text, size_pt=10, base_bold=False, base_italic=False):
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            format_run(r, size_pt=size_pt, bold=base_bold, italic=base_italic)
        tok = m.group(0)
        if tok.startswith("**"):
            r = p.add_run(tok[2:-2])
            format_run(r, size_pt=size_pt, bold=True, italic=base_italic)
        elif tok.startswith("*"):
            r = p.add_run(tok[1:-1])
            format_run(r, size_pt=size_pt, bold=base_bold, italic=True)
        else:
            r = p.add_run(tok[1:-1])
            format_run(r, font_name="Courier New", size_pt=max(8, size_pt - 1), bold=base_bold, italic=base_italic)
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        format_run(r, size_pt=size_pt, bold=base_bold, italic=base_italic)


def style_table(tbl, col_widths_mm, alignments):
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    tblBorders = OxmlElement("w:tblBorders")
    for side, sz in [("top", "6"), ("bottom", "6")]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), sz)
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), "auto")
        tblBorders.append(node)
    for side in ["left", "right", "insideV", "insideH"]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:val"), "none")
        tblBorders.append(node)
    tblPr.append(tblBorders)

    col_dxa = [int(round(w * 56.6929)) for w in col_widths_mm]
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(sum(col_dxa)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.insert(0, tblW)
    tbl.autofit = False

    for r_idx, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        is_hdr = r_idx == 0
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_dxa[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(col_dxa[c_idx]))
            tcW.set(qn("w:type"), "dxa")
            tcPr.insert(0, tcW)

            tcMar = OxmlElement("w:tcMar")
            for mname, val in [("top", 40), ("bottom", 40), ("left", 55), ("right", 55)]:
                mn = OxmlElement(f"w:{mname}")
                mn.set(qn("w:w"), str(val))
                mn.set(qn("w:type"), "dxa")
                tcMar.append(mn)
            tcPr.append(tcMar)

            if is_hdr:
                tcBorders = OxmlElement("w:tcBorders")
                b = OxmlElement("w:bottom")
                b.set(qn("w:val"), "single")
                b.set(qn("w:sz"), "4")
                b.set(qn("w:color"), "auto")
                tcBorders.append(b)
                tcPr.append(tcBorders)

            p = cell.paragraphs[0]
            p.alignment = alignments[c_idx]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05


def compute_col_widths(rows, total_mm=160.0):
    ncols = len(rows[0])
    max_lens = [max(len(r[c]) for r in rows) for c in range(ncols)]
    capped = [min(max(l, 6), 48) for l in max_lens]
    s = sum(capped)
    return [round(total_mm * w / s, 1) for w in capped]


def md_to_docx(md_path: Path, docx_path: Path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(25)
    sec.bottom_margin = Mm(25)
    sec.left_margin = Mm(25)
    sec.right_margin = Mm(25)

    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            i += 1
            continue

        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.05
            pPr = p._p.get_or_add_pPr()
            pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:fill="F4F4F5"/>'))
            r = p.add_run("\n".join(code_lines))
            format_run(r, font_name="Courier New", size_pt=8.5)
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            hdr_cells = [c.strip() for c in stripped.strip("|").split("|")]
            sep_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = []
            for sc in sep_cells:
                if sc.startswith(":") and sc.endswith(":"):
                    aligns.append(WD_ALIGN_PARAGRAPH.CENTER)
                elif sc.endswith(":"):
                    aligns.append(WD_ALIGN_PARAGRAPH.RIGHT)
                else:
                    aligns.append(WD_ALIGN_PARAGRAPH.LEFT)
            rows = [hdr_cells]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                while len(cells) < len(hdr_cells):
                    cells.append("")
                rows.append(cells[: len(hdr_cells)])
                i += 1

            tbl = doc.add_table(rows=len(rows), cols=len(hdr_cells))
            widths = compute_col_widths(rows, total_mm=160.0)
            for r_idx, r_vals in enumerate(rows):
                for c_idx, val in enumerate(r_vals):
                    p = tbl.rows[r_idx].cells[c_idx].paragraphs[0]
                    add_inline_runs(p, val, size_pt=8.5, base_bold=(r_idx == 0))
            style_table(tbl, widths, aligns)
            p_sp = doc.add_paragraph()
            p_sp.paragraph_format.space_before = Pt(0)
            p_sp.paragraph_format.space_after = Pt(4)
            continue

        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            add_inline_runs(p, stripped[2:], size_pt=13, base_bold=True)
            i += 1
            continue

        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_inline_runs(p, stripped[3:], size_pt=11, base_bold=True)
            i += 1
            continue

        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            add_inline_runs(p, stripped[4:], size_pt=10, base_bold=True)
            i += 1
            continue

        if stripped.startswith("- "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6)
            p.paragraph_format.first_line_indent = Mm(-3.5)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.1
            add_inline_runs(p, "• " + stripped[2:], size_pt=9.5)
            i += 1
            continue

        # Normal paragraph (coalesce consecutive non-special lines)
        para_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt == "---" or nxt.startswith(("#", "- ", "|", "```")):
                break
            para_lines.append(nxt)
            i += 1
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.1
        add_inline_runs(p, " ".join(para_lines), size_pt=10)

    # Strip metadata for double-blind safety
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.core_properties.comments = ""
    doc.core_properties.title = ""
    doc.core_properties.subject = ""
    doc.core_properties.keywords = ""

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(OUT_DIR), str(docx_path)],
        check=True,
        capture_output=True,
    )
    print(f"Built {docx_path.name} and PDF in {OUT_DIR}")


def main():
    md_to_docx(BASE_DIR / "manuscript" / "supplementary_material.md", OUT_DIR / "supplementary_material.docx")
    md_to_docx(BASE_DIR / "docs" / "response_to_reviewers.md", OUT_DIR / "response_to_reviewers.docx")


if __name__ == "__main__":
    main()
