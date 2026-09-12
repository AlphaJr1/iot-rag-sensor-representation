# Manuskrip Jurnal JIKI: Evaluasi Strategi Representasi Sensor pada RAG Hidroponik NFT

Repositori ini memuat naskah ilmiah, data hasil riset empiris, skrip otomasi visualisasi, dan artefak panduan untuk publikasi pada **Jurnal Ilmu Komputer dan Informasi (JIKI)**.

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
│   ├── draft.docx                  # Naskah Microsoft Word untuk review/revisi dosen
│   ├── references.bib              # Daftar 22 referensi ilmiah lengkap tanpa singkatan
│   ├── IEEEtran.cls                # File class dokumen IEEEtran (kompilasi mandiri/Overleaf)
│   ├── pics/                       # 6 gambar dan diagram pendukung naskah (300 DPI)
│   │   ├── rag_architecture.png
│   │   ├── faith_cu_distribution.png
│   │   ├── scenario_comparison.png
│   │   ├── arrow_plot.png
│   │   ├── dual_heatmap_scenario.png
│   │   └── failure_rate.png
│   └── output/                     # Hasil kompilasi final (PDF)
│       ├── manuscript.pdf          # PDF dari LaTeX (8 halaman, A4)
│       └── manuscript_docx.pdf     # PDF dari DOCX (8 halaman)
│
├── data/                           # [DATASET HASIL PENELITIAN VALID]
│   ├── eval_questions.json         # 240 pertanyaan uji acuan (taksonomi T1-T4)
│   ├── results_final.csv           # 720 sampel evaluasi (skor Faithfulness, CU, latency)
│   ├── results_enriched.csv        # Data kualitatif lengkap (alasan juri RAGAS, context, ground truth)
│   ├── generated_answers/          # Respon mentah model per strategi (A, B, C)
│   │   ├── answers_strategy_a.json
│   │   ├── answers_strategy_b.json
│   │   └── answers_strategy_c.json
│   └── summaries/                  # Rangkuman statistik agregat (Data Tabel Paper)
│       ├── phase2_comparison.csv   # Data Tabel 2 (Perbandingan Strategi)
│       ├── phase2_per_scenario.csv # Data Tabel 3 (Degradasi per Skenario Sensor)
│       ├── phase2_per_type.csv     # Data Tabel 4 (Breakdown Taksonomi Kueri)
│       ├── phase2_summary.txt      # Ringkasan teks statistik median & failure rate
│       └── evaluation_summary.json # Ringkasan evaluasi ringkas
│
├── scripts/                        # [SKRIP OTOMASI & REPRODUCIBILITY]
│   ├── analyze_results.py          # Hitung ulang dan simpan ringkasan tabel ke data/summaries/
│   ├── generate_charts.py          # Render ulang 5 grafik ke manuscript/pics/ (300 DPI)
│   ├── generate_rag_architecture.py # Render ulang diagram arsitektur RAG ke manuscript/pics/
│   └── build_docx.py               # Render ulang naskah draft.docx dari template JIKI
│
└── jiki_artifacts/                 # [ARTEFAK ACUAN JURNAL JIKI]
    ├── AuthorGuideline_JIKI.docx   # Panduan penulisan resmi DOCX
    ├── mainTemplate_JIKI.tex       # Template resmi LaTeX JIKI
    ├── bare_conf.pdf               # Contoh visual kompilasi asli
    ├── IEEEtran_HOWTO.pdf          # Panduan lengkap IEEEtran
    └── style_packages/             # Paket style dan referensi bawaan jurnal
```

---

## Panduan Penggunaan & Kompilasi

### 1. Kompilasi Naskah LaTeX (PDF)
Menggunakan compiler Tectonic:
```bash
cd manuscript
tectonic main.tex -o output/
mv output/main.pdf output/manuscript.pdf
```

Atau menggunakan TeX Live standar:
```bash
cd manuscript
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
mv main.pdf output/manuscript.pdf
```

### 2. Menghitung Ulang Statistik Tabel
Jika terdapat pembaruan data evaluasi:
```bash
python3 scripts/analyze_results.py
```

### 3. Regenerasi Gambar dan Diagram (300 DPI)
```bash
python3 scripts/generate_charts.py
python3 scripts/generate_rag_architecture.py
```

### 4. Regenerasi Berkas Word (DOCX)
```bash
python3 scripts/build_docx.py
```
