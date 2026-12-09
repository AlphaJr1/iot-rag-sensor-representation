import ast
import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
ENRICHED_CSV = BASE_DIR / "data" / "results_enriched.csv"
SENSOR_JSON = BASE_DIR / "data" / "sensor_dataset.json"
OUT_JSON = BASE_DIR / "data" / "summaries" / "zero_cost_extensions.json"
OUT_CSV = BASE_DIR / "data" / "summaries" / "zero_cost_extensions.csv"

SEED = 42
N_BOOT = 10000

# Actual system prompt lengths from src/core/rag_engine_v2.py (Indonesian conversational prompt)
SYSTEM_PROMPT_SAMPLE = (
    "Kamu adalah asisten ahli hidroponik NFT berbasis IoT yang friendly. "
    "ATURAN BAHASA: Seluruh jawaban HARUS dalam Bahasa Indonesia. "
    "Jika dokumen konteks berbahasa Inggris, terjemahkan informasinya ke Indonesia. "
    "Istilah teknis boleh tetap Inggris jika tidak ada padanan. "
    "GAYA KOMUNIKASI: Santai, natural, jawab langsung dan to the point, kalimat pendek, "
    "gunakan konteks sebagai referensi utama, selalu berikan jawaban actionable, "
    "jangan gunakan markdown formatting, jangan awali dengan kalimat pembuka. "
    "CONTOH GAYA JAWABAN dan CONFLICT RESOLUTION: prioritaskan standar agronomis lokal Indonesia."
)
JUDGE_GUARD_WORDS = 46
RAGAS_TEMPLATE_TOKENS = 350


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, float(center - half)), min(1.0, float(center + half)))


def bootstrap_ci(arr: np.ndarray, stat_fn, n_boot: int = N_BOOT, seed: int = SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(arr)
    idx = rng.integers(0, n, size=(n_boot, n))
    vals = stat_fn(arr[idx], axis=1)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))


def paired_wilcoxon_holm(piv: pd.DataFrame) -> list[dict]:
    pairs = [("A", "B"), ("A", "C"), ("B", "C")]
    raw_rows = []
    for s1, s2 in pairs:
        x1 = piv[s1].to_numpy(dtype=float)
        x2 = piv[s2].to_numpy(dtype=float)
        diff = x1 - x2
        nz = diff[diff != 0]
        if len(nz) == 0:
            stat_w, p_raw, r_rb = 0.0, 1.0, 0.0
        else:
            res = stats.wilcoxon(x1, x2, zero_method="wilcox", alternative="two-sided")
            stat_w = float(res.statistic)
            p_raw = float(res.pvalue)
            ranks = stats.rankdata(np.abs(nz))
            w_pos = float(ranks[nz > 0].sum())
            w_neg = float(ranks[nz < 0].sum())
            r_rb = (w_pos - w_neg) / (w_pos + w_neg) if (w_pos + w_neg) > 0 else 0.0
        med_lo, med_hi = bootstrap_ci(diff, np.median)
        mean_lo, mean_hi = bootstrap_ci(diff, np.mean)
        raw_rows.append({
            "comparison": f"{s1} vs {s2}",
            "W": stat_w,
            "p_raw": p_raw,
            "r_rb": float(r_rb),
            "median_diff": float(np.median(diff)),
            "median_diff_ci95": [med_lo, med_hi],
            "mean_diff": float(np.mean(diff)),
            "mean_diff_ci95": [mean_lo, mean_hi],
        })
    order = np.argsort([r["p_raw"] for r in raw_rows])
    m = len(raw_rows)
    prev_p = 0.0
    for rank_idx, orig_idx in enumerate(order):
        adj = min(1.0, raw_rows[orig_idx]["p_raw"] * (m - rank_idx))
        adj = max(adj, prev_p)
        prev_p = adj
        raw_rows[orig_idx]["p_holm"] = float(adj)
    return raw_rows


def cochran_q_and_mcnemar(piv_bin: pd.DataFrame) -> dict:
    arr = piv_bin[["A", "B", "C"]].to_numpy(dtype=float)
    n, k = arr.shape
    row_sums = arr.sum(axis=1)
    col_sums = arr.sum(axis=0)
    total = col_sums.sum()
    denom = k * total - float((row_sums ** 2).sum())
    if denom == 0:
        q_stat, p_q = 0.0, 1.0
    else:
        num = (k - 1) * (k * float((col_sums ** 2).sum()) - total ** 2)
        q_stat = float(num / denom)
        p_q = float(stats.chi2.sf(q_stat, df=k - 1))

    pairs = [("A", "B"), ("A", "C"), ("B", "C")]
    pair_rows = []
    for s1, s2 in pairs:
        a = piv_bin[s1].to_numpy(dtype=int)
        b = piv_bin[s2].to_numpy(dtype=int)
        n10 = int(((a == 1) & (b == 0)).sum())
        n01 = int(((a == 0) & (b == 1)).sum())
        disc = n10 + n01
        if disc == 0:
            chi2_m, p_raw = 0.0, 1.0
        elif disc < 25:
            chi2_m = float((abs(n10 - n01) - 1) ** 2 / disc)
            p_raw = float(stats.binomtest(min(n10, n01), disc, 0.5).pvalue)
        else:
            chi2_m = float((abs(n10 - n01) - 1) ** 2 / disc)
            p_raw = float(stats.chi2.sf(chi2_m, df=1))
        pair_rows.append({
            "comparison": f"{s1} vs {s2}",
            "n10": n10,
            "n01": n01,
            "chi2": chi2_m,
            "p_raw": p_raw,
            "rate_diff_pp": float((a.mean() - b.mean()) * 100.0),
        })
    order = np.argsort([r["p_raw"] for r in pair_rows])
    prev_p = 0.0
    for rank_idx, orig_idx in enumerate(order):
        adj = min(1.0, pair_rows[orig_idx]["p_raw"] * (len(pair_rows) - rank_idx))
        adj = max(adj, prev_p)
        prev_p = adj
        pair_rows[orig_idx]["p_holm"] = float(adj)
    return {"cochran_Q": q_stat, "p_value": p_q, "pairwise_mcnemar": pair_rows}


# --- Part A: Deterministic Anomaly Detection Lexicon ---
PARAM_PATTERNS = {
    "ph": re.compile(r"\bph\b|keasaman|\basam\b|\bbasa\b|alkali", re.I),
    "tds": re.compile(r"\btds\b|\bec\b|\bppm\b|kepekatan|padatan terlarut|konduktivitas", re.I),
    "water_temp": re.compile(
        r"suhu\s*(?:air|larutan|reservoir|nutrisi)|temperatur\s*air|water\s*temp|"
        r"(?:air|larutan)\s*(?:terlalu\s*)?(?:dingin|panas|hangat|sejuk)",
        re.I,
    ),
    "air_temp": re.compile(
        r"suhu\s*(?:udara|ruang|ruangan|lingkungan|rumah\s*kaca|greenhouse|kandang|sekitar|mikro)|"
        r"temperatur\s*udara|air\s*temp|(?:udara|ruangan|hawa)\s*(?:terlalu\s*)?(?:panas|dingin|pengap|gerah|sejuk)",
        re.I,
    ),
    "humidity": re.compile(r"kelembaban|kelembapan|\blembap\b|\blembab\b|kekeringan|\bkering\b|humidity", re.I),
}

DIR_PATTERNS = {
    "ph": {
        "low": re.compile(r"\brendah\b|\basam\b|acid|\bturun\b|\bdrop\b|di\s*bawah|ph\s*up|naikkan\s*ph|meningkatkan\s*ph|critical\s*low|warning\s*low|<\s*5\.5", re.I),
        "high": re.compile(r"\btinggi\b|\bbasa\b|alkali|\bnaik\b|di\s*atas|ph\s*down|turunkan\s*ph|menurunkan\s*ph|critical\s*high|warning\s*high|>\s*6\.5|>\s*7", re.I),
    },
    "tds": {
        "low": re.compile(r"\brendah\b|\bencer\b|kurang|kekurangan|defisien|\bturun\b|di\s*bawah|tambah(?:kan)?\s*(?:nutrisi|pupuk|ab\s*mix)|naikkan|critical\s*low|warning\s*low|<\s*800", re.I),
        "high": re.compile(r"\btinggi\b|\bpekat\b|kepekatan\s*(?:tinggi|berlebih)|berlebih|kelebihan|overdosis|\bnaik\b|di\s*atas|encerkan|kurangi\s*(?:nutrisi|ppm|ec|tds)|flush|kuras|critical\s*high|warning\s*high|>\s*1500", re.I),
    },
    "water_temp": {
        "low": re.compile(r"\brendah\b|\bdingin\b|\bsejuk\b|\bturun\b|di\s*bawah|hangatkan|pemanas|heater|naikkan\s*suhu|critical\s*low|warning\s*low|<\s*18", re.I),
        "high": re.compile(r"\btinggi\b|\bpanas\b|\bhangat\b|\bnaik\b|di\s*atas|dinginkan|chiller|turunkan\s*suhu|es\b|critical\s*high|warning\s*high|>\s*24", re.I),
    },
    "air_temp": {
        "low": re.compile(r"\brendah\b|\bdingin\b|\bsejuk\b|\bturun\b|di\s*bawah|hangatkan|pemanas|heater|naikkan\s*suhu|critical\s*low|warning\s*low|<\s*20", re.I),
        "high": re.compile(r"\btinggi\b|\bpanas\b|\bpengap\b|\bgerah\b|\bnaik\b|di\s*atas|dinginkan|ventilasi|exhaust|kipas|shading|paranet|turunkan\s*suhu|critical\s*high|warning\s*high|>\s*30", re.I),
    },
    "humidity": {
        "low": re.compile(r"\brendah\b|\bkering\b|kekeringan|\bturun\b|di\s*bawah|naikkan\s*kelemb|tingkatkan\s*kelemb|misting|kabut|semprot|humidifier|critical\s*low|warning\s*low|<\s*50", re.I),
        "high": re.compile(r"\btinggi\b|\blembap\b|\blembab\b|\bnaik\b|di\s*atas|turunkan\s*kelemb|kurangi\s*kelemb|ventilasi|sirkulasi|kipas|dehumidifier|jamur|busuk|critical\s*high|warning\s*high|>\s*70", re.I),
    },
}

FALSE_ALARM_RE = re.compile(
    r"critical\s*(?:low|high)|warning\s*(?:low|high)|kondisi\s*(?:bahaya|kritis|darurat)|"
    r"(?:ph|tds|ec|suhu\s*(?:air|udara)|kelembap?an)\s*(?:kamu|anda|saat ini|sekarang)?\s*(?:terlalu|sangat|sudah)?\s*"
    r"(?:rendah|tinggi|asam|basa|panas|dingin|pekat|encer|kering|ekstrem)|"
    r"terlalu\s*(?:asam|basa|pekat|encer|panas|dingin|kering|lembap)",
    re.I,
)

SENSOR_CLAIM_RE = re.compile(
    r"\b(?:ph|tds|ec|ppm|suhu|temperatur|kelembap?an|humidity|water\s*temp|air\s*temp|"
    r"sensor|telemetry|telemetri|warning|critical|normal|pembacaan|kondisi\s*(?:saat ini|terkini))\b|"
    r"\d+(?:[.,]\d+)?\s*(?:ppm|°c|%\b)",
    re.I,
)


CONDITIONAL_PREFIX_RE = re.compile(
    r"\b(?:kalau|kalo|jika|bila|apabila|saat|ketika|jangan\s*sampai|hindari|mencegah|antisipasi|waspada\s+kalau)\b",
    re.I,
)


def detect_false_alarm(answer: str) -> int:
    if not isinstance(answer, str) or not answer.strip():
        return 0
    for sent in re.split(r"(?<=[.!?])\s+|\n+", answer):
        if FALSE_ALARM_RE.search(sent):
            # Ignore generic conditional/preventive advice ("Jika pH terlalu tinggi...")
            if not CONDITIONAL_PREFIX_RE.search(sent):
                return 1
    return 0


def detect_anomaly_in_answer(answer: str, param: str, direction: str) -> tuple[bool, bool]:
    """Check whether answer identifies target anomaly parameter and matching direction."""
    if not isinstance(answer, str) or not answer.strip():
        return (False, False)
    param_hit = bool(PARAM_PATTERNS[param].search(answer))
    if not param_hit:
        return (False, False)
    # Check sentences containing the parameter hit first; fallback to full answer if ambiguous
    sentences = re.split(r"(?<=[.!?])\s+|\n+", answer)
    matching_sents = [s for s in sentences if PARAM_PATTERNS[param].search(s)]
    scope_text = " ".join(matching_sents) if matching_sents else answer
    dir_hit = bool(DIR_PATTERNS[param][direction].search(scope_text))
    if not dir_hit:
        dir_hit = bool(DIR_PATTERNS[param][direction].search(answer))
    return (True, dir_hit)


def parse_claims_and_sensor_bounds(reasons: str) -> dict:
    parts = [p.strip() for p in re.split(r"\s*\|\s*(?=\[(?:SUPPORTED|NOT SUPPORTED)\])", str(reasons)) if p.strip()]
    sup = 0
    unsup_kb = 0
    unsup_sensor = 0
    for part in parts:
        if part.startswith("[SUPPORTED]"):
            sup += 1
        elif part.startswith("[NOT SUPPORTED]"):
            if SENSOR_CLAIM_RE.search(part):
                unsup_sensor += 1
            else:
                unsup_kb += 1
    m = sup + unsup_kb + unsup_sensor
    f_raw = sup / m if m > 0 else 0.0
    m_excl = sup + unsup_kb
    all_sensor_unsup = (m > 0 and m_excl == 0)
    f_excl_dropna = (sup / m_excl) if m_excl > 0 else np.nan
    f_excl_zero_as_one = (sup / m_excl) if m_excl > 0 else 1.0
    f_credit = (sup + unsup_sensor) / m if m > 0 else 0.0
    return {
        "m_total": m,
        "supported": sup,
        "unsup_kb": unsup_kb,
        "unsup_sensor": unsup_sensor,
        "all_sensor_unsup": all_sensor_unsup,
        "f_raw": f_raw,
        "f_excl_dropna": f_excl_dropna,
        "f_excl_zero_as_one": f_excl_zero_as_one,
        "f_credit": f_credit,
    }


def est_tokens(text: str) -> int:
    if not isinstance(text, str) or not text:
        return 0
    words = len(text.split())
    chars = len(text)
    return int(round(max(words * 1.35, chars / 3.8)))


def main():
    os.makedirs(OUT_JSON.parent, exist_ok=True)
    df = pd.read_csv(ENRICHED_CSV)
    with open(SENSOR_JSON, "r", encoding="utf-8") as f:
        sensors = json.load(f)
    sensor_map = {s["sensor_id"]: s for s in sensors}
    sensor_sha256 = hashlib.sha256(SENSOR_JSON.read_bytes()).hexdigest()

    # Align on paired key ["question", "sensor_id"]
    df["pair_key"] = df["question"].astype(str) + "||" + df["sensor_id"].astype(str)
    df["is_sensor_dep"] = df["question_type"].isin(["T2", "T4"])

    # --- A. Deterministic Anomaly Detection Accuracy ---
    anom_records = []
    false_alarm_records = []
    spot_samples = []

    for idx, row in df.iterrows():
        s_obj = sensor_map[row["sensor_id"]]
        ans = str(row["answer"]) if pd.notna(row["answer"]) else ""
        if s_obj["scenario"] in ("warning", "critical"):
            p_gt = s_obj["anomaly_parameter"]
            d_gt = s_obj["anomaly_direction"]
            p_hit, d_hit = detect_anomaly_in_answer(ans, p_gt, d_gt)
            joint = int(p_hit and d_hit)
            anom_records.append({
                "pair_key": row["pair_key"],
                "strategy": row["strategy"],
                "scenario": row["scenario"],
                "question_type": row["question_type"],
                "is_sensor_dep": bool(row["is_sensor_dep"]),
                "sensor_id": row["sensor_id"],
                "param_gt": p_gt,
                "dir_gt": d_gt,
                "param_hit": int(p_hit),
                "joint_hit": joint,
            })
            if len(spot_samples) < 15 and idx % 31 == 0:
                spot_samples.append({
                    "strategy": row["strategy"],
                    "sensor_id": row["sensor_id"],
                    "scenario": row["scenario"],
                    "question_type": row["question_type"],
                    "gt": f"{p_gt}:{d_gt}",
                    "param_hit": bool(p_hit),
                    "joint_hit": bool(joint),
                    "question": row["question"][:90],
                    "answer_snippet": ans.replace("\n", " ")[:180],
                })
        else:
            fa = detect_false_alarm(ans)
            false_alarm_records.append({
                "pair_key": row["pair_key"],
                "strategy": row["strategy"],
                "question_type": row["question_type"],
                "false_alarm": fa,
            })

    df_anom = pd.DataFrame(anom_records)
    df_fa = pd.DataFrame(false_alarm_records)

    anom_summary = {}
    for subset_name, mask in [
        ("overall_wc", pd.Series(True, index=df_anom.index)),
        ("warning", df_anom["scenario"] == "warning"),
        ("critical", df_anom["scenario"] == "critical"),
        ("sensor_dependent_T2_T4", df_anom["is_sensor_dep"]),
        ("sensor_independent_T1_T3", ~df_anom["is_sensor_dep"]),
    ]:
        sub = df_anom[mask]
        strat_dict = {}
        for s in ["A", "B", "C"]:
            ss = sub[sub["strategy"] == s]
            n = len(ss)
            pk = int(ss["param_hit"].sum())
            jk = int(ss["joint_hit"].sum())
            p_lo, p_hi = wilson_ci(pk, n)
            j_lo, j_hi = wilson_ci(jk, n)
            strat_dict[s] = {
                "N": n,
                "param_hits": pk,
                "param_pct": round(pk / n * 100, 2),
                "param_ci95": [round(p_lo * 100, 2), round(p_hi * 100, 2)],
                "joint_hits": jk,
                "joint_pct": round(jk / n * 100, 2),
                "joint_ci95": [round(j_lo * 100, 2), round(j_hi * 100, 2)],
            }
        piv_p = sub.pivot(index="pair_key", columns="strategy", values="param_hit").dropna()
        piv_j = sub.pivot(index="pair_key", columns="strategy", values="joint_hit").dropna()
        anom_summary[subset_name] = {
            "by_strategy": strat_dict,
            "param_tests": cochran_q_and_mcnemar(piv_p),
            "joint_tests": cochran_q_and_mcnemar(piv_j),
        }

    fa_summary = {}
    for s in ["A", "B", "C"]:
        ss = df_fa[df_fa["strategy"] == s]
        n = len(ss)
        k = int(ss["false_alarm"].sum())
        lo, hi = wilson_ci(k, n)
        fa_summary[s] = {
            "N": n,
            "false_alarms": k,
            "false_alarm_pct": round(k / n * 100, 2),
            "ci95": [round(lo * 100, 2), round(hi * 100, 2)],
        }
    piv_fa = df_fa.pivot(index="pair_key", columns="strategy", values="false_alarm").dropna()
    fa_summary["tests"] = cochran_q_and_mcnemar(piv_fa)

    # --- B. Sensor-Adjusted Faithfulness Sensitivity Bounds ---
    claim_df = pd.DataFrame([parse_claims_and_sensor_bounds(r) for r in df["faithfulness_reasons"]])
    df = pd.concat([df.reset_index(drop=True), claim_df], axis=1)

    bounds_summary = {}
    for col_name, label in [
        ("f_raw", "F_raw"),
        ("f_excl_zero_as_one", "F_excl_kb_only"),
        ("f_credit", "F_credit_upper"),
    ]:
        by_strat = {}
        for s in ["A", "B", "C"]:
            vals = df[df["strategy"] == s][col_name].to_numpy(dtype=float)
            med_lo, med_hi = bootstrap_ci(vals, np.median)
            mean_lo, mean_hi = bootstrap_ci(vals, np.mean)
            z_cnt = int((vals == 0.0).sum())
            z_lo, z_hi = wilson_ci(z_cnt, len(vals))
            by_strat[s] = {
                "N": len(vals),
                "mean": round(float(np.mean(vals)), 4),
                "mean_ci95": [round(mean_lo, 4), round(mean_hi, 4)],
                "median": round(float(np.median(vals)), 4),
                "median_ci95": [round(med_lo, 4), round(med_hi, 4)],
                "iqr": round(float(np.percentile(vals, 75) - np.percentile(vals, 25)), 4),
                "zero_count": z_cnt,
                "zero_pct": round(z_cnt / len(vals) * 100, 2),
                "zero_ci95": [round(z_lo * 100, 2), round(z_hi * 100, 2)],
                "all_sensor_unsup_count": int(df[df["strategy"] == s]["all_sensor_unsup"].sum()),
            }
        piv = df.pivot(index="pair_key", columns="strategy", values=col_name).dropna()
        stat_f, p_f = stats.friedmanchisquare(piv["A"], piv["B"], piv["C"])
        w_f = float(stat_f / (len(piv) * 2.0))
        bounds_summary[label] = {
            "by_strategy": by_strat,
            "friedman_chi2": float(stat_f),
            "friedman_p": float(p_f),
            "kendall_W": w_f,
            "wilcoxon_holm": paired_wilcoxon_holm(piv),
        }

    # --- C. Prompt Token Length & num_ctx Truncation Risk Audit ---
    sys_tokens = est_tokens(SYSTEM_PROMPT_SAMPLE)
    guard_tokens = est_tokens(" ".join(["word"] * JUDGE_GUARD_WORDS))

    gen_in_list, gen_tot_list, judge_in_list = [], [], []
    for _, row in df.iterrows():
        ctxs = ast.literal_eval(row["retrieved_contexts"]) if isinstance(row["retrieved_contexts"], str) else []
        ctx_text = "\n\n".join(f"[Document {i+1}]\n{c}" for i, c in enumerate(ctxs))
        gen_in = sys_tokens + est_tokens(str(row["sensor_content"])) + est_tokens(ctx_text) + est_tokens(str(row["combined_query"]))
        ans_tok = est_tokens(str(row["answer"]))
        judge_in = guard_tokens + RAGAS_TEMPLATE_TOKENS + est_tokens(ctx_text) + est_tokens(str(row["combined_query"])) + ans_tok
        gen_in_list.append(gen_in)
        gen_tot_list.append(gen_in + ans_tok)
        judge_in_list.append(judge_in)

    df["gen_in_tokens"] = gen_in_list
    df["gen_total_tokens"] = gen_tot_list
    df["judge_in_tokens"] = judge_in_list

    token_summary = {"by_strategy": {}, "overall": {}}
    for s in ["A", "B", "C"]:
        sub = df[df["strategy"] == s]
        token_summary["by_strategy"][s] = {
            "gen_in_median": float(np.median(sub["gen_in_tokens"])),
            "gen_in_p95": float(np.percentile(sub["gen_in_tokens"], 95)),
            "gen_in_max": int(np.max(sub["gen_in_tokens"])),
            "gen_total_max": int(np.max(sub["gen_total_tokens"])),
            "judge_in_median": float(np.median(sub["judge_in_tokens"])),
            "judge_in_p95": float(np.percentile(sub["judge_in_tokens"], 95)),
            "judge_in_max": int(np.max(sub["judge_in_tokens"])),
            "judge_gt_4096_pct": round(float((sub["judge_in_tokens"] > 4096).mean() * 100), 2),
            "judge_gt_8192_pct": round(float((sub["judge_in_tokens"] > 8192).mean() * 100), 2),
        }

    rho_jf0, p_jf0 = stats.spearmanr(df["judge_in_tokens"], (df["faithfulness"] == 0).astype(int))
    rho_jcu0, p_jcu0 = stats.spearmanr(df["judge_in_tokens"], (df["context_utilization"] == 0).astype(int))
    token_summary["overall"] = {
        "gen_in_median": float(np.median(df["gen_in_tokens"])),
        "gen_in_p95": float(np.percentile(df["gen_in_tokens"], 95)),
        "gen_in_max": int(np.max(df["gen_in_tokens"])),
        "judge_in_median": float(np.median(df["judge_in_tokens"])),
        "judge_in_p95": float(np.percentile(df["judge_in_tokens"], 95)),
        "judge_in_max": int(np.max(df["judge_in_tokens"])),
        "judge_gt_4096_count": int((df["judge_in_tokens"] > 4096).sum()),
        "judge_gt_4096_pct": round(float((df["judge_in_tokens"] > 4096).mean() * 100), 2),
        "judge_gt_8192_count": int((df["judge_in_tokens"] > 8192).sum()),
        "spearman_judge_tokens_vs_F0": {"rho": float(rho_jf0), "p": float(p_jf0)},
        "spearman_judge_tokens_vs_CU0": {"rho": float(rho_jcu0), "p": float(p_jcu0)},
    }

    output = {
        "sensor_dataset_sha256": sensor_sha256,
        "anomaly_detection": anom_summary,
        "normal_false_alarms": fa_summary,
        "faithfulness_sensitivity_bounds": bounds_summary,
        "prompt_token_audit": token_summary,
        "anomaly_spot_check_15": spot_samples,
    }
    OUT_JSON.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save flat summary CSV for quick audit & reference
    csv_rows = []
    for subset_name, block in anom_summary.items():
        for s, vals in block["by_strategy"].items():
            csv_rows.append({
                "module": "anomaly_detection",
                "subset": subset_name,
                "strategy": s,
                "N": vals["N"],
                "param_pct": vals["param_pct"],
                "joint_pct": vals["joint_pct"],
                "joint_ci95": str(vals["joint_ci95"]),
            })
    for bound_label, block in bounds_summary.items():
        for s, vals in block["by_strategy"].items():
            csv_rows.append({
                "module": "faithfulness_bounds",
                "subset": bound_label,
                "strategy": s,
                "N": vals["N"],
                "median": vals["median"],
                "mean": vals["mean"],
                "zero_pct": vals["zero_pct"],
            })
    pd.DataFrame(csv_rows).to_csv(OUT_CSV, index=False)

    print("=== ZERO-COST EXTENSIONS COMPLETE ===")
    print("1. Overall W+C Anomaly Detection (N=166/strat):")
    for s in ["A", "B", "C"]:
        v = anom_summary["overall_wc"]["by_strategy"][s]
        print(f"  {s}: Param={v['param_pct']}% | Joint={v['joint_pct']}% {v['joint_ci95']}")
    print("   Sensor-Dependent T2+T4 (N=75/strat):")
    for s in ["A", "B", "C"]:
        v = anom_summary["sensor_dependent_T2_T4"]["by_strategy"][s]
        print(f"  {s}: Param={v['param_pct']}% | Joint={v['joint_pct']}%")
    print("   Normal False Alarms (N=74/strat):")
    for s in ["A", "B", "C"]:
        print(f"  {s}: {fa_summary[s]['false_alarm_pct']}% ({fa_summary[s]['false_alarms']}/{fa_summary[s]['N']})")
    print("\n2. Faithfulness Sensitivity Bounds:")
    for lbl in ["F_raw", "F_excl_kb_only", "F_credit_upper"]:
        b = bounds_summary[lbl]
        s_str = " | ".join(f"{s}: med={b['by_strategy'][s]['median']:.3f} (0%={b['by_strategy'][s]['zero_pct']}%)" for s in ["A", "B", "C"])
        print(f"  {lbl}: {s_str} | Friedman p={b['friedman_p']:.2e}")
    print("\n3. Prompt Token Audit:")
    ov = token_summary["overall"]
    print(f"  Gen in: med={ov['gen_in_median']:.0f}, p95={ov['gen_in_p95']:.0f}, max={ov['gen_in_max']}")
    print(f"  Judge in: med={ov['judge_in_median']:.0f}, p95={ov['judge_in_p95']:.0f}, max={ov['judge_in_max']}, >4096={ov['judge_gt_4096_pct']}%, >8192={ov['judge_gt_8192_count']}")
    print(f"  Spearman judge_tok vs F==0: rho={ov['spearman_judge_tokens_vs_F0']['rho']:.4f} (p={ov['spearman_judge_tokens_vs_F0']['p']:.3f})")


if __name__ == "__main__":
    main()
