# Manuskrip Jurnal JIKI: Evaluasi Strategi Representasi Sensor pada RAG Hidroponik NFT

Repositori ini memuat naskah ilmiah dan artefak panduan untuk publikasi pada **Jurnal Ilmu Komputer dan Informasi (JIKI)**.

## Penulis
- **Adrian Alfajri** (Mahasiswa) - `064002200009@std.trisakti.ac.id`
- **Binti Solihah** (Pembimbing Utama) - `binti.solihah@trisakti.ac.id`
- **Abdul Rochman** (Pembimbing Pendamping) - `abdul.rochman@trisakti.ac.id`

Jurusan Informatika, Fakultas Teknologi Industri, Universitas Trisakti.

---

## Struktur Repositori

```text
jiki-paper/
├── .gitignore
├── README.md
│
├── manuscript/                     # [FOLDER KERJA AKTIF]
│   ├── main.tex                    # Naskah utama LaTeX (A4, 8 halaman, IEEEtran)
│   ├── draft.docx                  # Naskah Microsoft Word untuk review/revisi
│   ├── references.bib              # Daftar 22 referensi ilmiah lengkap
│   ├── IEEEtran.cls                # File class dokumen IEEEtran
│   ├── pics/                       # Gambar dan diagram pendukung naskah
│   │   ├── rag_architecture.png
│   │   ├── faith_cu_distribution.png
│   │   ├── scenario_comparison.png
│   │   ├── arrow_plot.png
│   │   ├── dual_heatmap_scenario.png
│   │   └── failure_rate.png
│   └── output/                     # Hasil kompilasi final (PDF)
│       ├── manuscript.pdf          # PDF dari LaTeX (8 halaman)
│       └── manuscript_docx.pdf     # PDF dari DOCX (8 halaman)
│
└── jiki_artifacts/                 # [ARTEFAK ACUAN JURNAL]
    ├── AuthorGuideline_JIKI.docx   # Panduan penulisan resmi DOCX
    ├── mainTemplate_JIKI.tex       # Template resmi LaTeX JIKI
    ├── bare_conf.pdf               # Contoh visual kompilasi asli
    ├── IEEEtran_HOWTO.pdf          # Panduan lengkap IEEEtran
    └── style_packages/             # Paket style dan referensi bawaan
```

---

## Cara Kompilasi LaTeX

### Menggunakan Tectonic (Rekomendasi)
```bash
cd manuscript
tectonic main.tex -o output/
mv output/main.pdf output/manuscript.pdf
```

### Menggunakan TeX Live (pdflatex & bibtex)
```bash
cd manuscript
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
mv main.pdf output/manuscript.pdf
```
