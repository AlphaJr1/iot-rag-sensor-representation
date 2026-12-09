# Supplementary Material: Sensor Representation Strategies in RAG Assistants for NFT Hydroponics

*(Prepared for double-blind peer review; all author and institutional identifiers omitted.)*

## Component-to-Source Mapping

The main manuscript refers to pipeline components by function. Their implementations in the replication package are:

| Component (manuscript term) | Source file |
| :--- | :--- |
| Seeded synthetic profile generator | `step1_generate_sensor.py` |
| Threshold-mapping module (Table 2, Strategy B) | `helpers.py` |
| Deployed RAG pipeline (hybrid retrieval, region cascade, reranking, generation) | `rag_engine_v2.py`, `quick_wins_rag.py` |
| Answer generation runner | `step3_v2_generate_answers.py` |
| Unified 720-row evaluation dataset | `results_final.csv` |
| Enriched forensic annotations | `results_enriched.csv` |
| Synthetic sensor dataset (60 profiles) | `sensor_dataset.json` |
| Verified qualitative cases (Table 9) | `verified_qualitative_cases.json` |
| Judge language-guard instruction | `JUDGE_LANGUAGE_GUARD` constant |

## Supplementary Note A: Actual Prompt Templates and Assembly

To ensure full reproducibility, the exact prompt structures implemented in `rag_engine_v2.py`, `step3_v2_generate_answers.py`, and `helpers.py` are documented below.

### A.1 Generator System Prompt v2 (Indonesian)

The generator (`gemma4:31b`, `temperature = 0.1`, `top_p = 0.9`, `num_predict = 1024`) switches between two Indonesian system prompts based on the mean retrieval score (`avg_score < 0.5` vs. `avg_score >= 0.5`). Both prompts enforce mandatory Indonesian output (translating English context chunks), casual conversational tone (*nih*, *ya*, *sih*, *tuh*), no markdown formatting (`*`, `**`, `_`), no conversational filler openers, actionable troubleshooting, and prioritization of local Indonesian agronomic thresholds when source conflicts arise. When `avg_score < 0.5`, the prompt instructs:

```text
Kamu adalah asisten ahli hidroponik NFT berbasis IoT. Jawab menggunakan konteks yang tersedia sebaik mungkin. Jika relevansi konteks rendah, awali jawaban dengan: "Berdasarkan info yang ada: " Jangan pernah menolak menjawab - selalu berikan info yang actionable. [...] CONFLICT RESOLUTION: Jika ada konflik threshold antara sumber Indonesia dan internasional, prioritaskan standar agronomis lokal Indonesia.
```

*English summary:* Act as an IoT-based NFT hydroponics expert; answer in natural conversational Indonesian using retrieved context, prefix low-relevance answers with `"Berdasarkan info yang ada: "`, never refuse to answer, and prioritize Indonesian agronomic thresholds on conflicts.

### A.2 Final Prompt Assembly and Strategy Formats

In `step3_v2_generate_answers.py` and `rag_engine_v2.py`, `sensor_content` is concatenated with the user question to form `combined_query = f"{sensor_content}\n\n{question}"` for retrieval, and also injected as `Sensor Data:` into the generator prompt:

```text
{current_system_prompt}

Sensor Data: {sensor_content}

Context:
[Document 1]
{chunk_1} ...

Question: {combined_query}

Answer:
```

**Strategy A (`format_sensor_raw`)** formats `sensor_content` as:

```text
Current sensor readings:
pH: {ph}
TDS: {tds} ppm
Water temp: {water_temp}°C
Air temp: {air_temp}°C
Humidity: {humidity}%
```

**Strategy B (`to_rule_based`)** formats `sensor_content` as:

```text
System status:
pH: {status_ph}
TDS: {status_tds}
Water temp: {status_water_temp}
Air temp: {status_air_temp}
Humidity: {status_humidity}
```

**Strategy C (`to_natural_language`)** calls `gemma4:31b` at `temperature = 0.0` with the Rule-Based status block and strict rules prohibiting parameter names, numeric digits, and monitoring-report tone:

```text
Translate this rule-based status to natural description: [pH..Humidity statuses] ... Tulis 2-3 kalimat yang mendeskripsikan apa yang seseorang akan amati di ruang tanam ini sekarang. ATURAN KETAT: Deskripsikan tanda yang bisa diamati ... JANGAN sebutkan nama parameter (pH, TDS, EC, persentase kelembapan, angka suhu); JANGAN sebutkan nilai atau pengukuran numerik; Tulis dalam Bahasa Indonesia yang natural dan percakapan.
```

---

## Supplementary Note B: Complete Descriptive Statistics and Artifact Integrity

Table S1 provides complete parametric and non-parametric descriptive statistics per strategy × scenario cell across all 720 evaluated responses, verifying exact consistency with the main manuscript. Evaluation used RAGAS v0.4.3 default prompts with `gpt-oss:120b` (`JUDGE_LANGUAGE_GUARD` system prompt) via Ollama Cloud (`num_ctx` and quantization at service defaults).

### Table S1. Complete Descriptive Statistics per Strategy-by-Scenario Cell ($N = 720$ Total Rows)

| Strategy | Scenario | Metric | $N$ | Mean | SD | Median | IQR | % == 0.0 | % <= 0.1 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A (Raw) | Normal | Faithfulness | 74 | 0.280 | 0.239 | 0.231 | 0.284 | 10.8 | 25.7 |
| A (Raw) | Warning | Faithfulness | 82 | 0.166 | 0.208 | 0.100 | 0.267 | 37.8 | 51.2 |
| A (Raw) | Critical | Faithfulness | 84 | 0.165 | 0.218 | 0.080 | 0.211 | 29.8 | 58.3 |
| A (Raw) | Normal | Context Util. | 74 | 0.773 | 0.255 | 0.887 | 0.415 | 1.4 | 1.4 |
| A (Raw) | Warning | Context Util. | 82 | 0.542 | 0.374 | 0.517 | 0.717 | 19.5 | 19.5 |
| A (Raw) | Critical | Context Util. | 84 | 0.570 | 0.351 | 0.679 | 0.554 | 19.0 | 19.0 |
| B (Rule-Based) | Normal | Faithfulness | 74 | 0.398 | 0.255 | 0.354 | 0.364 | 4.1 | 13.5 |
| B (Rule-Based) | Warning | Faithfulness | 82 | 0.252 | 0.237 | 0.167 | 0.378 | 18.3 | 36.6 |
| B (Rule-Based) | Critical | Faithfulness | 84 | 0.222 | 0.202 | 0.167 | 0.249 | 15.5 | 35.7 |
| B (Rule-Based) | Normal | Context Util. | 74 | 0.531 | 0.308 | 0.583 | 0.352 | 13.5 | 13.5 |
| B (Rule-Based) | Warning | Context Util. | 82 | 0.334 | 0.287 | 0.250 | 0.500 | 28.0 | 28.0 |
| B (Rule-Based) | Critical | Context Util. | 84 | 0.379 | 0.317 | 0.333 | 0.300 | 22.6 | 22.6 |
| C (Natural Language) | Normal | Faithfulness | 74 | 0.428 | 0.266 | 0.359 | 0.380 | 5.4 | 8.1 |
| C (Natural Language) | Warning | Faithfulness | 82 | 0.399 | 0.266 | 0.351 | 0.381 | 6.1 | 17.1 |
| C (Natural Language) | Critical | Faithfulness | 84 | 0.376 | 0.244 | 0.308 | 0.358 | 6.0 | 13.1 |
| C (Natural Language) | Normal | Context Util. | 74 | 0.311 | 0.429 | 0.000 | 0.839 | 62.2 | 62.2 |
| C (Natural Language) | Warning | Context Util. | 82 | 0.209 | 0.343 | 0.000 | 0.462 | 69.5 | 69.5 |
| C (Natural Language) | Critical | Context Util. | 84 | 0.235 | 0.355 | 0.000 | 0.379 | 63.1 | 63.1 |

### Artifact Integrity SHA-256 Checksums

Reported in `evaluation_summary.json` and `zero_cost_extensions.json`:

- `results_final.csv` (720 rows): `856b00781ecb8a81ff91b3ff6affcdad397326346b479588eaa171af8f73bdcd`
- `results_enriched.csv` (720 rows): `2aed23de0834c6323507128f5fd772b37f866f5382d0a207cf6efb64661b0ea1`
- `sensor_dataset.json` (60 profiles): `30fc8f0fbf9b39c4ef5a55a1d6a7539935d646d129972d91a1d905fdb7708712`
