import os
import shutil
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "manuscript", "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def build_latex():
    print("=== Compiling LaTeX (Tectonic) ===")
    main_tex = os.path.join(BASE_DIR, "manuscript", "main.tex")
    tectonic_bin = shutil.which("tectonic") or "/opt/homebrew/bin/tectonic"
    subprocess.run([tectonic_bin, "-o", OUTPUT_DIR, main_tex], check=True)
    raw_pdf = os.path.join(OUTPUT_DIR, "main.pdf")
    target_pdf = os.path.join(OUTPUT_DIR, "main_latex.pdf")
    if os.path.exists(raw_pdf):
        os.replace(raw_pdf, target_pdf)
        print(f"-> Generated {target_pdf}")

def build_docx():
    print("\n=== Building Word Document & DOCX PDF ===")
    docx_script = os.path.join(BASE_DIR, "scripts", "build_docx.py")
    subprocess.run(["uv", "run", "--with", "python-docx", "python", docx_script], check=True)
    soffice_bin = shutil.which("soffice") or (
        "/Applications/LibreOffice.app/Contents/MacOS/soffice"
        if os.path.exists("/Applications/LibreOffice.app/Contents/MacOS/soffice")
        else None
    )
    if soffice_bin:
        draft_docx = os.path.join(BASE_DIR, "manuscript", "draft.docx")
        subprocess.run([soffice_bin, "--headless", "--convert-to", "pdf", draft_docx, "--outdir", OUTPUT_DIR], check=True)
        raw_pdf = os.path.join(OUTPUT_DIR, "draft.pdf")
        target_pdf = os.path.join(OUTPUT_DIR, "draft_docx.pdf")
        if os.path.exists(raw_pdf):
            os.replace(raw_pdf, target_pdf)
            print(f"-> Generated {target_pdf}")

if __name__ == "__main__":
    build_latex()
    build_docx()
    print("\nAll builds completed successfully.")
