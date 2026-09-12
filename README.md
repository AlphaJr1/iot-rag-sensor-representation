# Evaluasi Strategi Representasi Sensor pada RAG Hidroponik NFT

[![Paper-Status](https://img.shields.io/badge/Status-Review-informational)](#sitasi)
[![Target-Journal](https://img.shields.io/badge/Target-Jurnal%20JIKI%20(UI)-blue)](#penulis)
[![Dataset-Size](https://img.shields.io/badge/Dataset-720%20Evaluated%20Queries-success)](#dataset--taksonomi-evaluasi)
[![Framework](https://img.shields.io/badge/Evaluator-RAGAS%20Framework-orange)](#reproduksi-hasil)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

Repositori ini memuat dataset evaluasi empiris, skrip analisis statistik, visualisasi 300 DPI, dan naskah publikasi untuk **Jurnal Ilmu Komputer dan Informasi (JIKI)**. Riset ini mengkaji pengaruh format data sensor telemetri terhadap halusinasi dan pemanfaatan konteks pada arsitektur Retrieval-Augmented Generation (RAG) untuk otomasi greenhouse hidroponik NFT.

![Arsitektur RAG Sensor](manuscript/pics/rag_architecture.png)

---

## Temuan Kunci Penelitian

Sebagian besar implementasi RAG dirancang untuk dokumen tekstual statis. Ketika dihadapkan pada data numerik telemetri sensor IoT yang fluktuatif, model bahasa kerap mengalami halusinasi atau mengabaikan konteks numerik.

Penelitian ini mengevaluasi 3 strategi representasi sensor terhadap 240 kueri uji (total 720 respons LLM yang dinilai):

| Strategi | Format Representasi | Faithfulness (Median) | Failure Rate (%) | Context Utilization (Median) |
|---|---|:---:|:---:|:---:|
| **Strategi A** | Raw JSON mentah | 0.119 | 26.67% | **0.700** |
| **Strategi B** | Rule-Based Table (Markdown) | 0.222 | 12.92% | 0.333 |
| **Strategi C** | Natural Language (Naratif Deskriptif) | **0.342** | **5.83%** | 0.000 |

![Distribusi Skor Evaluasi](manuscript/pics/faith_cu_distribution.png)

### Insight Utama:
1. **Representasi Naratif Menekan Halusinasi**: Strategi C menghasilkan skor *Faithfulness* tertinggi (0.342) dan memangkas angka kegagalan faktual hingga 5.83% (turun lebih dari 4x lipat dibanding Raw JSON).
2. **Trade-off Pemanfaatan Konteks**: Format numerik mentah (Strategi A) mencatat *Context Utilization* tertinggi (0.700) namun sangat rentan halusinasi saat parameter lingkungan berada pada fase *warning* atau *critical*.
3. **Ketahanan Skenario Kritis**: Pada skenario anomali sensor (EC pekat, pH ekstrem), strategi berbasis aturan dan teks naratif menjaga konsistensi jawaban lebih stabil dibanding format JSON terstruktur mentah.

---

## Dataset & Taksonomi Evaluasi

Dataset uji dirancang berimbang untuk mencakup variasi kondisi operasional riil greenhouse:

* **Skenario Sensor (3 Kelas)**:
  * `Normal` (74 kueri): seluruh parameter (pH, TDS/EC, suhu air, suhu ruang, kelembaban) dalam batas optimal.
  * `Warning` (82 kueri): 1-2 parameter menyentuh batas toleransi kritis.
  * `Critical` (84 kueri): anomali multi-parameter yang memerlukan penanganan darurat.
* **Taksonomi Kueri (T1 - T4)**:
  * `T1` (Faktual Tunggal): pembacaan langsung satu sensor spesifik.
  * `T2` (Status & Komparasi): verifikasi ambang batas dan kestabilan nutrisi.
  * `T3` (Rekomendasi Tindakan): anjuran mitigasi berdasarkan status sensor saat ini.
  * `T4` (Inferensi Multi-Sensor): korelasi lintas parameter (misal: pengaruh suhu air terhadap konduktivitas elektrik nutrisi).

Seluruh sampel tersimpan pada folder `data/` dalam format JSON dan CSV siap pakai.

---

## Struktur Repositori

```text
jiki-paper/
├── data/                           # Dataset evaluasi empiris
│   ├── eval_questions.json         # 240 kueri acuan taksonomi T1-T4
│   ├── results_final.csv           # 720 sampel evaluasi (skor metrik kuantitatif)
│   ├── results_enriched.csv        # Data kualitatif (ground truth, context, penalaran juri)
│   ├── generated_answers/          # Respon mentah model tiap strategi (A, B, C)
│   └── summaries/                  # Agregat statistik pendukung tabel naskah
├── manuscript/                     # Naskah ilmiah JIKI
│   ├── main.tex                    # Dokumen LaTeX (format 8 halaman IEEEtran A4)
│   ├── draft.docx                  # Naskah Word untuk proses telaah
│   ├── references.bib              # 22 referensi primer terverifikasi
│   ├── pics/                       # Gambar naskah standar publikasi (300 DPI)
│   └── output/                     # Berkas PDF final terkompilasi
├── scripts/                        # Otomasi analisis & visualisasi
│   ├── analyze_results.py          # Kalkulasi metrik statistik & ekspor tabel
│   ├── generate_charts.py          # Render grafik distribusi & perbandingan (300 DPI)
│   ├── generate_rag_architecture.py# Render diagram alur arsitektur RAG
│   └── build_docx.py               # Generator naskah Word dari template
├── jiki_artifacts/                 # Pedoman dan template resmi JIKI UI
├── requirements.txt                # Kebutuhan pustaka Python
└── README.md
```

---

## Reproduksi Hasil

### 1. Persiapan Lingkungan
```bash
git clone https://github.com/adrianalfajri/jiki-paper.git
cd jiki-paper
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Menghitung Ulang Statistik Evaluasi
Untuk mereproduksi data ringkasan pada `data/summaries/`:
```bash
python3 scripts/analyze_results.py
```

### 3. Regenerasi Gambar Publikasi (300 DPI)
Untuk merender ulang seluruh grafik di `manuscript/pics/`:
```bash
python3 scripts/generate_charts.py
python3 scripts/generate_rag_architecture.py
```

### 4. Kompilasi Manuskrip LaTeX ke PDF
Menggunakan Tectonic:
```bash
cd manuscript
tectonic main.tex -o output/
mv output/main.pdf output/manuscript.pdf
```

Atau menggunakan TeX Live (pdflatex):
```bash
cd manuscript
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
mv main.pdf output/manuscript.pdf
```

---

## Sitasi

```bibtex
@article{alfajri2026evaluasi,
  title   = {Evaluasi Strategi Representasi Sensor pada RAG Hidroponik NFT},
  author  = {Alfajri, Adrian and Solihah, Binti and Rochman, Abdul},
  journal = {Jurnal Ilmu Komputer dan Informasi (JIKI)},
  year    = {2026},
  volume  = {19},
  number  = {1},
  pages   = {1--8}
}
```

---

## Penulis

* **Adrian Alfajri** - `064002200009@std.trisakti.ac.id`
* **Binti Solihah** - `binti.solihah@trisakti.ac.id`
* **Abdul Rochman** - `abdul.rochman@trisakti.ac.id`

Jurusan Informatika, Fakultas Teknologi Industri, Universitas Trisakti, Jakarta, Indonesia.
