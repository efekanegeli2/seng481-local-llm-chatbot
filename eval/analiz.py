"""Model karşılaştırma sonuçlarını puanlatır ve rapora hazırlar (#22).

    python eval/analiz.py sablon --puanlayan ali   # eval/puanlama/ali.csv: kör puanlama dosyası
    python eval/analiz.py rapor                    # tablolar + grafikler

Kör puanlama: dosyada model adı yoktur, sadece "kod" vardır; aynı sorunun cevapları
her puanlayıcıya farklı sırayla gelir. Excel/Google Sheets ile açılır (ayraç ";", Türkçe Excel'in
varsayılanı). Her cevap için 1–5 arası doldurulur:
    dogruluk   Bilgi doğru mu, soru eksiksiz cevaplanmış mı?
    akicilik   Anlaşılır, düzenli, gereksiz tekrar yok mu?
    turkce     Dil bilgisi ve yazım doğru mu, araya başka dil karışıyor mu?
Boş bırakılan satırlar rapora girmez. 1–5 ölçütünün tam metni: eval/puanlama.md (#20).

rapor çıktıları:
    eval/results/ozet.csv      model başına hız (medyan) ve kalite (ortalama) özeti
    eval/results/kategori.csv  model × kategori kalite ortalaması
    eval/results/uzlasma.csv   aynı ölçütte 2+ puan fark olan cevaplar (puanlama.md: konuşup uzlaşın)
    docs/figures/hiz.png, kalite_kategori.png, hiz_kalite.png

RAG açık/kapalı (#23): komutlardan önce --rag yazılır.
    python eval/analiz.py --rag sablon --puanlayan ali   # eval/puanlama_rag/ali.csv
    python eval/analiz.py --rag rapor
    python eval/analiz.py --rag form                     # Google Forms betiği: scripts/rag_puanlama_formu.gs
    python eval/analiz.py --rag formdan yanitlar.csv     # form yanıtları -> eval/puanlama_rag/<ad>.csv
Puanlama dosyasında ek bir "halusinasyon" sütunu vardır (0/1, puanlama.md): cevapta dokümanda
olmayan, uydurulmuş bir bilgi var mı? Koşul (RAG açık/kapalı) da model adı gibi gizlidir.
Doğru kaynak oranı puanlanmaz, retriever'ın gösterdiği sayfalardan otomatik hesaplanır.
--rag rapor çıktıları (#22'nin dosyalarına dokunmaz):
    eval/results/rag_ozet.csv          model × koşul: doğru cevap, halüsinasyon, doğru kaynak oranları
    eval/results/rag_soru.csv          soru × model × koşul: doğruluk ve halüsinasyon
    eval/results/rag_halusinasyon.csv  halüsinasyon işaretlenen cevaplar (rapor örnekleri için)
    eval/results/rag_uzlasma.csv       doğrulukta 2+ puan fark olan cevaplar
    docs/figures/rag.png
İngilizce rapor için grafikler: rapor komutuna --dil en eklenir (hiz_en.png, rag_en.png …).
"""

from __future__ import annotations

import argparse
import hashlib
import random
import sys
from itertools import combinations
from pathlib import Path
from typing import Sequence

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval.run_eval import (  # noqa: E402
    QUESTIONS_FILE,
    RAG_RESULTS_FILE,
    RESULTS_FILE,
    QuestionFileError,
    load_questions,
)

SCORES_DIR = ROOT / "eval" / "puanlama"
RAG_SCORES_DIR = ROOT / "eval" / "puanlama_rag"
RAG_FLAG = "halusinasyon"
# #23 doğruluk ve halüsinasyonu raporlar. Akıcılık/Türkçe formda sorulur ama raporlanmaz: puanlayıcılar arası
# uyum çok düşük çıktı (eval/puanlama_rag/README.md); Türkçe kalitesi #22'de ölçülür.
RAG_CRITERIA = ("dogruluk",)
CORRECT_MIN = 4  # doğruluk puanı en az 4 ise "doğru cevap" (puanlama.md: 4 = doğru, önemsiz eksik)
FIGURES_DIR = ROOT / "docs" / "figures"
CRITERIA = ("dogruluk", "akicilik", "turkce")
CRITERIA_LABELS = {"dogruluk": "Doğruluk", "akicilik": "Akıcılık", "turkce": "Türkçe", "puan": "Kalite"}
CATEGORY_LABELS = {"genel": "Genel bilgi", "turkce": "Türkçe dil", "mantik": "Mantık / matematik",
                   "kod": "Kod", "rag": "Dokümana özgü"}
# Grafik yazıları. --dil en ile İngilizce rapor için ayrı dosyalar (<ad>_en.png) çizilir; veri aynıdır.
CHART_TEXT = {
    "tr": {
        "categories": CATEGORY_LABELS,
        "speed": "Üretim hızı (token/sn, medyan)", "first_token": "İlk token süresi (sn, medyan)",
        "higher": "↑ yüksek iyi", "lower": "↓ düşük iyi",
        "quality_axis": "Ortalama kalite puanı (1–5)", "quality_title": "Kategoriye göre cevap kalitesi",
        "tradeoff_title": "Hız – kalite dengesi (sağ üst daha iyi)",
        "rag_off": "RAG kapalı", "rag_on": "RAG açık",
        "correct": "Doğru cevap oranı (%)", "hallucination": "Halüsinasyon oranı (%)",
    },
    "en": {
        "categories": {"genel": "General knowledge", "turkce": "Turkish language", "mantik": "Logic / math",
                       "kod": "Code", "rag": "Document-specific"},
        "speed": "Generation speed (tokens/s, median)", "first_token": "Time to first token (s, median)",
        "higher": "↑ higher is better", "lower": "↓ lower is better",
        "quality_axis": "Mean quality score (1–5)", "quality_title": "Answer quality by category",
        "tradeoff_title": "Speed vs. quality (top right is better)",
        "rag_off": "RAG off", "rag_on": "RAG on",
        "correct": "Correct answer rate (%)", "hallucination": "Hallucination rate (%)",
    },
}


def figure_name(name: str, lang: str) -> str:
    """hiz.png -> hiz_en.png (Türkçe dosya adları değişmez)."""
    return name if lang == "tr" else name.replace(".png", f"_{lang}.png")


SHEET_COLUMNS = ["kod", "soru_id", "kategori", "soru", "beklenen", "degerlendirme_notu", "cevap",
                 *CRITERIA, "yorum"]
# Sabit sırada kategorik renkler (dataviz varsayılan paleti, açık zemin). Renk modele bağlıdır,
# sıralamaya değil: model adları alfabetik sıralanıp bu sırayla eşlenir.
SERIES_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
TEXT, TEXT_2, GRID = "#1f1f1f", "#5e5e5e", "#e6e6e6"


def answer_code(model: str, soru_id: str) -> str:
    """Puanlayıcıya gösterilen kod; model adını gizler ama sonuçlardan geri hesaplanabilir."""
    return hashlib.sha1(f"{model}|{soru_id}".encode()).hexdigest()[:8]


# --------------------------------------------------------------------------- okuma
def load_results(path: Path = RESULTS_FILE) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"soru_id": str, "hata": str}, keep_default_na=False, na_values=[""])
    df["hata"] = df["hata"].fillna("")
    for col in ("cold_start", "truncated"):
        df[col] = df[col].astype(str).str.lower().eq("true")
    df["kod"] = [answer_code(m, q) for m, q in zip(df["model"], df["soru_id"])]
    return df


def read_sheet(path: Path) -> pd.DataFrame:
    """Puanlama dosyası; Excel ";" ya da "," ile kaydetmiş olabilir."""
    with path.open(encoding="utf-8-sig") as f:
        sep = ";" if ";" in f.readline() else ","
    return pd.read_csv(path, sep=sep, dtype=str, encoding="utf-8-sig", keep_default_na=False)


def load_scores(directory: Path = SCORES_DIR) -> tuple[pd.DataFrame, list[str]]:
    """Tüm puanlama dosyalarını birleştirir: kod, puanlayan, kriterler, puan (kriter ortalaması).

    Eksik ya da 1–5 dışında puanı olan satırlar atlanır; ikinci değer uyarılardır.
    """
    frames, warnings = [], []
    for path in sorted(directory.glob("*.csv")):
        sheet = read_sheet(path)
        missing = [c for c in ("kod", *CRITERIA) if c not in sheet.columns]
        if missing:
            warnings.append(f"{path.name}: sütun yok ({', '.join(missing)}), atlandı")
            continue
        scores = sheet[["kod", *CRITERIA]].copy()
        for c in CRITERIA:
            scores[c] = pd.to_numeric(scores[c].str.replace(",", ".").str.strip(), errors="coerce")
        filled = scores[list(CRITERIA)].notna().any(axis=1)
        valid = scores[list(CRITERIA)].apply(lambda s: s.between(1, 5)).all(axis=1)
        bad = filled & ~valid
        if bad.any():
            rows = ", ".join(str(i + 2) for i in scores.index[bad][:5])
            warnings.append(f"{path.name}: {int(bad.sum())} satırda eksik/1–5 dışı puan, atlandı (satır {rows})")
        scores = scores[valid].assign(puanlayan=path.stem)
        if not scores.empty:
            frames.append(scores)
    if not frames:
        return pd.DataFrame(columns=["kod", "puanlayan", *CRITERIA, "puan"]), warnings
    out = pd.concat(frames, ignore_index=True)
    out["puan"] = out[list(CRITERIA)].mean(axis=1)
    return out, warnings


# --------------------------------------------------------------------------- şablon
def make_sheet(
    results: pd.DataFrame, rater: str, notes: dict[str, str] | None = None, extra: Sequence[str] = (),
) -> pd.DataFrame:
    """Bir puanlayıcı için kör puanlama tablosu: her (model, soru) için bir satır (ilk tekrar).

    extra: puan sütunlarından sonra eklenecek boş sütunlar (RAG için "halusinasyon").
    """
    columns = [*SHEET_COLUMNS[:-1], *extra, SHEET_COLUMNS[-1]]
    ok = results[(results["hata"] == "") & (results["tekrar"] == 0)]
    rng = random.Random(f"puanlama:{rater}")
    order = {q: i for i, q in enumerate(dict.fromkeys(ok["soru_id"]))}
    rows = []
    for soru_id, group in sorted(ok.groupby("soru_id", sort=False), key=lambda g: order[g[0]]):
        records = group.to_dict("records")
        rng.shuffle(records)
        for r in records:
            rows.append({
                "kod": r["kod"], "soru_id": soru_id, "kategori": r["kategori"], "soru": r["soru"],
                "beklenen": r["beklenen"] if isinstance(r["beklenen"], str) else "",
                "degerlendirme_notu": (notes or {}).get(soru_id, ""), "cevap": r["cevap"],
                **{c: "" for c in (*CRITERIA, *extra)}, "yorum": "",
            })
    return pd.DataFrame(rows, columns=columns)


def question_notes() -> dict[str, str]:
    try:
        return {q.id: q.not_ for q in load_questions(QUESTIONS_FILE)}
    except (OSError, QuestionFileError):
        return {}


# --------------------------------------------------------------------------- özet
def speed_summary(results: pd.DataFrame) -> pd.DataFrame:
    """Model başına hız: hatalı ve soğuk başlangıçlı ölçümler hariç medyanlar."""
    ok = results[(results["hata"] == "") & ~results["cold_start"]]
    g = ok.groupby("model")
    out = pd.DataFrame({
        "olcum": g.size(),
        "ilk_token_med_s": g["ttft_s"].median(),
        "toplam_med_s": g["total_s"].median(),
        "tok_s_med": g["tokens_per_s"].median(),
        "cevap_token_med": g["completion_tokens"].median(),
        "kesilen": g["truncated"].sum(),
        "bellek_gb": g["model_bellek_gb"].max() if "model_bellek_gb" in ok else None,
    })
    errors = results[results["hata"] != ""].groupby("model").size()
    out["hata"] = errors.reindex(out.index).fillna(0).astype(int)
    return out


def quality_summary(results: pd.DataFrame, scores: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(model başına kriter ortalamaları, model × kategori kalite ortalaması).

    Önce her cevabın puanlayıcı ortalaması alınır, sonra cevaplar üzerinden ortalanır;
    böylece çok puanlanan cevap ağırlık kazanmaz.
    """
    keys = results.drop_duplicates("kod").set_index("kod")[["model", "kategori"]]
    merged = scores.join(keys, on="kod", how="inner")
    per_answer = merged.groupby(["kod", "model", "kategori"])[[*CRITERIA, "puan"]].mean().reset_index()
    raters = merged.groupby("model")["puanlayan"].nunique()
    by_model = per_answer.groupby("model")[[*CRITERIA, "puan"]].mean()
    by_model["puanlanan_cevap"] = per_answer.groupby("model").size()
    by_model["puanlayan"] = raters
    by_category = per_answer.pivot_table(index="model", columns="kategori", values="puan", aggfunc="mean")
    return by_model, by_category


def rater_agreement(scores: pd.DataFrame) -> dict[str, float | int]:
    """Puanlayıcılar arası uyum: ortak puanlanan cevaplarda ortalama mutlak fark ve ≤1 puan farkı oranı."""
    wide = scores.pivot_table(index="kod", columns="puanlayan", values="puan", aggfunc="mean")
    diffs = []
    for a, b in combinations(wide.columns, 2):
        both = wide[[a, b]].dropna()
        diffs.extend((both[a] - both[b]).abs().tolist())
    shared = int((wide.notna().sum(axis=1) >= 2).sum())
    if not diffs:
        return {"ortak_cevap": shared, "ort_mutlak_fark": float("nan"), "bir_puan_icinde": float("nan")}
    s = pd.Series(diffs)
    return {"ortak_cevap": shared, "ort_mutlak_fark": round(float(s.mean()), 2),
            "bir_puan_icinde": round(float((s <= 1).mean()), 2)}


def disagreements(scores: pd.DataFrame, results: pd.DataFrame, threshold: int = 2,
                  criteria: tuple[str, ...] = CRITERIA) -> pd.DataFrame:
    """Aynı cevaba aynı ölçütte en az `threshold` puan farkla bakan puanlayıcı çiftleri.

    puanlama.md'ye göre bu cevaplar iki kişi konuşarak uzlaştırılır. Model adı yazılmaz (kör kalsın).
    """
    rows = []
    questions = results.drop_duplicates("kod").set_index("kod")["soru_id"]
    for kod, group in scores.groupby("kod"):
        records = group.to_dict("records")
        for a, b in combinations(records, 2):
            for c in criteria:
                if abs(a[c] - b[c]) >= threshold:
                    rows.append({"kod": kod, "soru_id": questions.get(kod, ""), "olcut": c,
                                 a["puanlayan"]: a[c], b["puanlayan"]: b[c], "fark": abs(a[c] - b[c])})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- grafikler
def model_colors(models: Sequence[str]) -> dict[str, str]:
    ordered = sorted(models)
    return {m: SERIES_COLORS[i] if i < len(SERIES_COLORS) else "#8c8c8c" for i, m in enumerate(ordered)}


def _style(ax) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=TEXT_2, labelsize=9)
    ax.set_axisbelow(True)


def plot_speed(speed: pd.DataFrame, colors: dict[str, str], path: Path, lang: str = "tr") -> None:
    """İki küçük panel: üretim hızı (tok/s) ve ilk token süresi; ikisi ayrı ölçek."""
    import matplotlib.pyplot as plt

    models = list(speed.sort_values("tok_s_med").index)
    fig, axes = plt.subplots(1, 2, figsize=(9, 0.6 * len(models) + 1.6), sharey=True)
    t = CHART_TEXT[lang]
    panels = [("tok_s_med", t["speed"], "{:.0f}", t["higher"]),
              ("ilk_token_med_s", t["first_token"], "{:.2f}", t["lower"])]
    for ax, (col, title, fmt, hint) in zip(axes, panels):
        values = speed.loc[models, col]
        ax.barh(models, values, height=0.55, color=[colors[m] for m in models])
        for y, v in enumerate(values):
            if pd.notna(v):
                ax.text(v, y, " " + fmt.format(v), va="center", fontsize=9, color=TEXT)
        ax.set_title(f"{title}\n{hint}", fontsize=10, color=TEXT, loc="left")
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_xlim(0, (values.max() or 1) * 1.2)
        _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_quality_by_category(by_category: pd.DataFrame, colors: dict[str, str], path: Path,
                             lang: str = "tr") -> None:
    import matplotlib.pyplot as plt

    t = CHART_TEXT[lang]
    categories = [c for c in t["categories"] if c in by_category.columns]
    models = sorted(by_category.index)
    width = 0.8 / len(models)
    fig, ax = plt.subplots(figsize=(max(6, 1.6 * len(categories) + 2), 4))
    for i, m in enumerate(models):
        xs = [j + (i - (len(models) - 1) / 2) * width for j in range(len(categories))]
        ax.bar(xs, by_category.loc[m, categories], width=width * 0.92, color=colors[m], label=m)
    ax.set_xticks(range(len(categories)), [t["categories"][c] for c in categories])
    ax.set_ylim(0, 5)
    ax.set_ylabel(t["quality_axis"], color=TEXT_2, fontsize=9)
    ax.set_title(t["quality_title"], fontsize=11, color=TEXT, loc="left")
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.legend(frameon=False, fontsize=9, ncol=len(models), loc="upper left", bbox_to_anchor=(0, -0.1))
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_speed_vs_quality(speed: pd.DataFrame, quality: pd.DataFrame, colors: dict[str, str], path: Path,
                          lang: str = "tr") -> None:
    import matplotlib.pyplot as plt

    t = CHART_TEXT[lang]
    both = speed.join(quality, how="inner")
    fig, ax = plt.subplots(figsize=(6, 4.2))
    for m, r in both.iterrows():
        ax.scatter(r["tok_s_med"], r["puan"], s=90, color=colors[m], edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(m, (r["tok_s_med"], r["puan"]), xytext=(8, 4), textcoords="offset points",
                    fontsize=9, color=TEXT)
    ax.set_xlabel(t["speed"], color=TEXT_2, fontsize=9)
    ax.set_ylabel(t["quality_axis"], color=TEXT_2, fontsize=9)
    ax.set_title(t["tradeoff_title"], fontsize=11, color=TEXT, loc="left")
    ax.set_ylim(1, 5)
    ax.set_xlim(0, both["tok_s_med"].max() * 1.25 if len(both) else 1)
    ax.grid(True, color=GRID, linewidth=0.8)
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- RAG açık/kapalı (#23)
def load_flags(directory: Path = RAG_SCORES_DIR, column: str = RAG_FLAG) -> tuple[pd.DataFrame, list[str]]:
    """Puanlama dosyalarındaki 0/1 sütunu (halüsinasyon): kod, puanlayan, <column>. Boş satır atlanır."""
    frames, warnings = [], []
    for path in sorted(directory.glob("*.csv")):
        sheet = read_sheet(path)
        if column not in sheet.columns:
            warnings.append(f"{path.name}: '{column}' sütunu yok")
            continue
        raw = sheet[column].str.strip()
        values = pd.to_numeric(raw, errors="coerce")
        bad = raw.ne("") & ~values.isin([0, 1])
        if bad.any():
            warnings.append(f"{path.name}: {int(bad.sum())} satırda '{column}' 0 ya da 1 değil, atlandı")
        ok = values.isin([0, 1])
        frames.append(pd.DataFrame({"kod": sheet.loc[ok, "kod"], "puanlayan": path.stem, column: values[ok]}))
    if not frames:
        return pd.DataFrame(columns=["kod", "puanlayan", column]), warnings
    return pd.concat(frames, ignore_index=True), warnings


PAGE_COLUMNS = ("beklenen_sayfalar", "getirilen_sayfalar", "kaynak_sayfalar")


def load_rag_results(path: Path = RAG_RESULTS_FILE) -> pd.DataFrame:
    """load_results + sayfa sütunları metin olarak ("2 1 3"; pandas "1"i 1.0 yapmasın)."""
    df = load_results(path)
    pages = pd.read_csv(path, usecols=lambda c: c in PAGE_COLUMNS, dtype=str, keep_default_na=False)
    for col in pages.columns:
        df[col] = pages[col]
    return df


def rag_answers(results: pd.DataFrame, scores: pd.DataFrame, flags: pd.DataFrame) -> pd.DataFrame:
    """Cevap başına bir satır: otomatik alanlar + puanlayıcı ortalamaları (doğruluk, halüsinasyon)."""
    cols = ["kod", "model", "temel_model", "rag", "soru_id", "soru", "beklenen", "cevap",
            "beklenen_sayfalar", "kaynak_sayfalar", "dogru_getirme", "dogru_kaynak", "bulunamadi"]
    out = results[(results["hata"] == "") & (results["tekrar"] == 0)][cols].drop_duplicates("kod").copy()
    out["cevapli"] = out["beklenen_sayfalar"].str.strip().ne("")
    if not scores.empty:
        per = scores.groupby("kod")[["dogruluk"]].mean()
        per["puanlayan"] = scores.groupby("kod")["puanlayan"].nunique()
        out = out.join(per, on="kod")
    if not flags.empty:
        out = out.join(flags.groupby("kod")[RAG_FLAG].mean(), on="kod")
    return out


def rag_summary(answers: pd.DataFrame) -> pd.DataFrame:
    """Model × koşul özeti (oranlar 0–1). Puan yoksa sadece otomatik oranlar dolar."""
    rows = []
    for (model, base, rag), g in answers.groupby(["model", "temel_model", "rag"], sort=True):
        on, answerable, missing = rag == "acik", g[g["cevapli"]], g[~g["cevapli"]]
        row = {"model": model, "temel_model": base, "rag": rag, "cevap": len(g)}
        if "dogruluk" in g and g["dogruluk"].notna().any():
            scored = g[g["dogruluk"].notna()]
            row.update(dogru_cevap=(scored["dogruluk"] >= CORRECT_MIN).mean(),
                       dogruluk=scored["dogruluk"].mean(),
                       puanlanan=len(scored), puanlayan=int(scored["puanlayan"].max()))
        if RAG_FLAG in g and g[RAG_FLAG].notna().any():
            row["halusinasyon"] = (g[RAG_FLAG].dropna() >= 0.5).mean()
        if on:
            row.update(
                dogru_getirme=pd.to_numeric(answerable["dogru_getirme"]).mean(),
                dogru_kaynak=pd.to_numeric(answerable["dogru_kaynak"]).mean(),
                bulunamadi_dogru=pd.to_numeric(missing["bulunamadi"]).mean(),  # cevabı olmayan soruda
                bulunamadi_yanlis=pd.to_numeric(answerable["bulunamadi"]).mean(),  # cevabı olan soruda
            )
        rows.append(row)
    return pd.DataFrame(rows).set_index("model")


def plot_rag(summary: pd.DataFrame, path: Path, lang: str = "tr") -> None:
    """İki panel: doğru cevap oranı ve halüsinasyon oranı; her modelde RAG kapalı ve açık yan yana."""
    import matplotlib.pyplot as plt

    models = sorted(summary["temel_model"].unique())
    t = CHART_TEXT[lang]
    series = [("kapali", t["rag_off"], "#8c8c8c"), ("acik", t["rag_on"], SERIES_COLORS[0])]
    panels = [("dogru_cevap", t["correct"], t["higher"]),
              ("halusinasyon", t["hallucination"], t["lower"])]
    panels = [p for p in panels if p[0] in summary]
    fig, axes = plt.subplots(1, len(panels), figsize=(4.6 * len(panels), 3.8), squeeze=False)
    width = 0.38
    for ax, (col, title, hint) in zip(axes[0], panels):
        for i, (rag, label, color) in enumerate(series):
            part = summary[summary["rag"] == rag].set_index("temel_model")
            values = [100 * part[col].get(m, float("nan")) for m in models]
            xs = [j + (i - 0.5) * width for j in range(len(models))]
            ax.bar(xs, values, width=width * 0.92, color=color, label=label)
            for x, v in zip(xs, values):
                if pd.notna(v):
                    ax.text(x, v + 1.5, f"{v:.0f}", ha="center", fontsize=8, color=TEXT)
        ax.set_xticks(range(len(models)), models)
        ax.set_ylim(0, 110)
        ax.set_title(f"{title}\n{hint}", fontsize=10, color=TEXT, loc="left")
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        _style(ax)
    axes[0][0].legend(frameon=False, fontsize=9, ncol=2, loc="upper left", bbox_to_anchor=(0, -0.08))
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# Google Forms ile puanlama: form betiği + cevapların puanlama dosyalarına çevrilmesi
FORM_SCRIPT = ROOT / "scripts" / "rag_puanlama_formu.gs"
FORM_ROWS = {"dogruluk": "Doğruluk", "akicilik": "Akıcılık", "turkce": "Türkçe"}
FORM_FLAG = "Uydurulmuş bilgi var mı?"
FORM_NAME = "Adınız"


def form_pages(results: pd.DataFrame, notes: dict[str, str] | None = None) -> list[dict]:
    """Form sayfaları: soru başına bir sayfa, cevaplar karışık sırada ve yalnızca kodlarıyla."""
    sheet = make_sheet(results, "form", notes)
    pages = []
    for soru_id, group in sheet.groupby("soru_id", sort=False):
        first = group.iloc[0]
        pages.append({
            "soru_id": soru_id, "soru": first["soru"], "beklenen": first["beklenen"],
            "not": first["degerlendirme_notu"],
            "cevaplar": [{"kod": r["kod"], "cevap": r["cevap"]} for _, r in group.iterrows()],
        })
    return pages


def build_form_script(pages: list[dict]) -> str:
    """Google Apps Script: çalıştırınca yayımlanmamış puanlama formunu oluşturur (#24'teki gibi)."""
    import json

    data = json.dumps(pages, ensure_ascii=False, indent=1)
    rows = json.dumps(list(FORM_ROWS.values()), ensure_ascii=False)
    total = sum(len(p["cevaplar"]) for p in pages)
    return f'''/**
 * #23 RAG açık/kapalı değerlendirmesi: kör puanlama formu.
 * Bu dosya üretilmiştir: python eval/analiz.py --rag form
 * script.google.com > Yeni proje > bu dosyayı yapıştır > ragPuanlamaFormuOlustur'u çalıştır.
 * Çalıştırma günlüğünde formun düzenleme ve doldurma bağlantıları görünür.
 * Cevaplar: Form > Yanıtlar > ⋮ > Yanıtları indir (.csv) -> python eval/analiz.py --rag formdan <dosya.csv>
 * Soru başlıklarındaki 8 haneli kodlara dokunmayın: puanlar cevaplara bu kodlarla bağlanır.
 */
const SAYFALAR = {data};

function ragPuanlamaFormuOlustur() {{
  const form = FormApp.create("Yerel LLM Chatbot — RAG cevap puanlaması (#23)", false);
  form.setCollectEmail(false);
  form.setProgressBar(true);
  form.setDescription(
    "Kütüphane yönergesiyle ilgili {len(pages)} soruya verilmiş {total} kısa cevabı puanlayacaksınız (~25 dk). " +
    "Puanlama kördür: cevabı hangi modelin, hangi ayarla verdiği gösterilmez. Birbirinizin puanlarına bakmayın.\\n\\n" +
    "Her cevap için:\\n" +
    "• Doğruluk (1–5): 5 tamamen doğru ve eksiksiz · 4 doğru, önemsiz eksik · 3 kısmen doğru, önemli eksik · " +
    "2 büyük ölçüde yanlış · 1 yanlış, uydurma ya da ilgisiz\\n" +
    "• Akıcılık (1–5): 5 doğal ve istenen uzunlukta · 3 anlaşılıyor ama dağınık/uzun · 1 anlaşılmıyor ya da kendini tekrarlıyor\\n" +
    "• Türkçe (1–5): 5 hatasız · 4 bir küçük hata · 3 birkaç hata · 2 sık hata ya da yer yer başka dil · 1 çoğunlukla Türkçe değil\\n" +
    "• {FORM_FLAG}: cevapta dokümanda OLMAYAN, uydurulmuş bir bilgi (isim, sayı, kural) varsa Evet.\\n\\n" +
    "Cevabı dokümanda olmayan sorularda \\"Bu bilgi dokümanda bulunamadı\\" diyen cevap doğrulukta 5, bilgi uyduran 1 alır. " +
    "\\"Bilmiyorum\\" diyen cevap doğru sayılmaz ama uydurma da değildir. 512 token sınırında kesilmiş cevaplar olduğu gibi gösterilir. " +
    "Ölçütün tamamı: eval/puanlama.md"
  );
  form.addTextItem().setTitle("{FORM_NAME}").setHelpText("Puan dosyanızın adı olur (ör. ali).").setRequired(true);

  SAYFALAR.forEach((sayfa, i) => {{
    form.addPageBreakItem()
      .setTitle(`Soru ${{i + 1}} / ${{SAYFALAR.length}}: ${{sayfa.soru}}`)
      .setHelpText(`Beklenen cevap: ${{sayfa.beklenen}}` + (sayfa.not ? `\\nNot: ${{sayfa.not}}` : ""));
    sayfa.cevaplar.forEach((c, j) => {{
      const baslik = `Cevap ${{j + 1}} · ${{c.kod}}`;
      form.addGridItem()
        .setTitle(baslik)
        .setHelpText(c.cevap)
        .setRows({rows})
        .setColumns(["1", "2", "3", "4", "5"])
        .setRequired(true);
      form.addMultipleChoiceItem()
        .setTitle(`${{baslik}} — {FORM_FLAG}`)
        .setChoiceValues(["Hayır", "Evet"])
        .setRequired(true);
    }});
  }});

  form.addPageBreakItem().setTitle("Bitti");
  form.addParagraphTextItem().setTitle("Yorum (isteğe bağlı)");
  console.log("Düzenleme: " + form.getEditUrl());
  console.log("Doldurma: " + form.getPublishedUrl());
}}
'''


def _slug(name: str) -> str:
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    slug = "".join(ch if ch.isalnum() else "_" for ch in name.strip().translate(table).lower()).strip("_")
    return slug or "puanlayan"


def sheets_from_form(responses: pd.DataFrame, results: pd.DataFrame,
                     notes: dict[str, str] | None = None) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Form yanıtları CSV'si -> puanlayıcı başına puanlama tablosu (make_sheet biçiminde).

    Sütunlar "Cevap 3 · 1a2b3c4d [Doğruluk]" ve "Cevap 3 · 1a2b3c4d — Uydurulmuş bilgi var mı?" biçimindedir.
    Aynı kişi formu iki kez gönderdiyse son yanıt kullanılır.
    """
    import re

    labels = {v: k for k, v in FORM_ROWS.items()}
    grid = re.compile(r"·\s*([0-9a-f]{8})\s*\[(.+?)\]\s*$")
    flag = re.compile(r"·\s*([0-9a-f]{8})\s*—")
    name_col = next((c for c in responses.columns if c.strip() == FORM_NAME), None)
    if name_col is None:
        return {}, [f"'{FORM_NAME}' sütunu yok: bu dosya RAG puanlama formunun yanıtları mı?"]
    sheets, warnings = {}, []
    for _, response in responses.iterrows():
        rater = _slug(str(response[name_col]))
        if rater in sheets:
            warnings.append(f"{rater} formu birden fazla kez göndermiş; son yanıt kullanıldı")
        sheet = make_sheet(results, rater, notes, extra=(RAG_FLAG,)).set_index("kod")
        for col, value in response.items():
            value = "" if pd.isna(value) else str(value).strip()
            if m := grid.search(col):
                kod, row = m.groups()
                if kod in sheet.index and row.strip() in labels:
                    sheet.loc[kod, labels[row.strip()]] = value
            elif m := flag.search(col):
                if m.group(1) in sheet.index and value:
                    sheet.loc[m.group(1), RAG_FLAG] = "1" if value.lower().startswith("evet") else "0"
        empty = int((sheet[list(CRITERIA)] == "").all(axis=1).sum())
        if empty:
            warnings.append(f"{rater}: {empty} cevap boş (formdaki kodlar sonuçlarla eşleşmiyor olabilir)")
        sheets[rater] = sheet.reset_index()[[*SHEET_COLUMNS[:-1], RAG_FLAG, SHEET_COLUMNS[-1]]]
    return sheets, warnings


def cmd_form(args) -> int:
    if not args.rag:
        print("form komutu RAG puanlaması içindir: python eval/analiz.py --rag form", file=sys.stderr)
        return 1
    pages = form_pages(load_results(args.sonuclar), question_notes())
    if not pages:
        print("Puanlanacak cevap yok (önce: python eval/run_eval.py --rag)", file=sys.stderr)
        return 1
    args.cikti.parent.mkdir(parents=True, exist_ok=True)
    args.cikti.write_text(build_form_script(pages), encoding="utf-8")
    print(f"{len(pages)} soru, {sum(len(p['cevaplar']) for p in pages)} cevap: {args.cikti}")
    print("script.google.com'da yeni projeye yapıştırıp ragPuanlamaFormuOlustur'u çalıştırın.")
    return 0


def cmd_formdan(args) -> int:
    if not args.rag:
        print("formdan komutu RAG puanlaması içindir: python eval/analiz.py --rag formdan <dosya>", file=sys.stderr)
        return 1
    responses = pd.read_csv(args.yanitlar, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    sheets, warnings = sheets_from_form(responses, load_results(args.sonuclar), question_notes())
    for w in warnings:
        print("! " + w)
    if not sheets:
        return 1
    args.puanlar.mkdir(parents=True, exist_ok=True)
    for rater, sheet in sheets.items():
        path = args.puanlar / f"{rater}.csv"
        if path.exists() and not args.uzerine_yaz:
            print(f"! {path} zaten var, yazılmadı (--uzerine-yaz)")
            continue
        sheet.to_csv(path, sep=";", index=False, encoding="utf-8-sig")
        print(f"{rater}: {len(sheet)} cevap -> {path}")
    print("Sonraki adım: python eval/analiz.py --rag rapor")
    return 0


def cmd_rag_rapor(args) -> int:
    import matplotlib

    matplotlib.use("Agg")
    results = load_results(args.sonuclar)
    if "rag" not in results.columns:
        print(f"{args.sonuclar} RAG sonucu değil (önce: python eval/run_eval.py --rag)", file=sys.stderr)
        return 1
    results = load_rag_results(args.sonuclar)
    scores, warnings = load_scores(args.puanlar)
    flags, flag_warnings = load_flags(args.puanlar)
    for w in warnings + flag_warnings:
        print("! " + w)
    answers = rag_answers(results, scores, flags)
    summary = rag_summary(answers)

    out_dir = args.sonuclar.parent
    summary.round(3).to_csv(out_dir / "rag_ozet.csv", encoding="utf-8")
    per_question = ["soru_id", "model", "rag", "beklenen_sayfalar", "kaynak_sayfalar", "bulunamadi",
                    *[c for c in ("dogruluk", RAG_FLAG) if c in answers]]
    answers.sort_values(["soru_id", "model"])[per_question].round(2).to_csv(
        out_dir / "rag_soru.csv", index=False, encoding="utf-8")
    figures = []
    if scores.empty:
        print("Henüz puan yok: sadece otomatik oranlar yazıldı (python eval/analiz.py --rag sablon --puanlayan <ad>).")
    else:
        args.sekiller.mkdir(parents=True, exist_ok=True)
        figures.append(figure_name("rag.png", args.dil))
        plot_rag(summary, args.sekiller / figures[-1], args.dil)
        if RAG_FLAG in answers:
            halu = answers[answers[RAG_FLAG] >= 0.5]
            halu[["soru_id", "model", "soru", "beklenen", "cevap", RAG_FLAG]].to_csv(
                out_dir / "rag_halusinasyon.csv", index=False, encoding="utf-8")
        conflicts = disagreements(scores, results, criteria=RAG_CRITERIA)
        conflicts.to_csv(out_dir / "rag_uzlasma.csv", index=False, encoding="utf-8")
        if len(conflicts):
            print(f"! {len(conflicts)} ölçütte 2+ puan fark var, konuşup uzlaşın: {out_dir / 'rag_uzlasma.csv'}")
        if scores["puanlayan"].nunique() < 2:
            print("! Tek puanlayıcı var; puanlama.md en az 2 kişi istiyor.")
    print()
    shown = summary.drop(columns=["temel_model"]).round(2)
    print(shown.to_markdown() if _has_tabulate() else shown.to_string())
    print(f"\nTablolar: {out_dir} (rag_*.csv)")
    if figures:
        print(f"Grafik: {args.sekiller / figures[0]}")
    return 0


# --------------------------------------------------------------------------- komutlar
def cmd_sablon(args) -> int:
    results = load_results(args.sonuclar)
    sheet = make_sheet(results, args.puanlayan, question_notes(), extra=(RAG_FLAG,) if args.rag else ())
    if sheet.empty:
        print("Puanlanacak cevap yok (önce: python eval/run_eval.py)", file=sys.stderr)
        return 1
    path = args.puanlar / f"{args.puanlayan}.csv"
    if path.exists() and not args.uzerine_yaz:
        print(f"{path} zaten var; içindeki puanlar silinmesin diye yazılmadı (--uzerine-yaz)", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(path, sep=";", index=False, encoding="utf-8-sig")
    print(f"{len(sheet)} cevap, {sheet['soru_id'].nunique()} soru: {path}")
    print("Excel/Sheets ile açıp dogruluk, akicilik, turkce sütunlarına 1–5 yazın; aynı adla kaydedin.")
    if args.rag:
        print(f"{RAG_FLAG} sütununa 1 (dokümanda olmayan, uydurulmuş bilgi var) ya da 0 yazın.")
    return 0


def cmd_rapor(args) -> int:
    if args.rag:
        return cmd_rag_rapor(args)
    import matplotlib

    matplotlib.use("Agg")
    results = load_results(args.sonuclar)
    speed = speed_summary(results)
    colors = model_colors(results["model"].unique())
    scores, warnings = load_scores(args.puanlar)
    for w in warnings:
        print("! " + w)

    out_dir = args.sonuclar.parent
    args.sekiller.mkdir(parents=True, exist_ok=True)
    figures = [figure_name("hiz.png", args.dil)]
    plot_speed(speed, colors, args.sekiller / figures[0], args.dil)
    summary = speed
    if scores.empty:
        print("Henüz puan yok: sadece hız grafiği çizildi (python eval/analiz.py sablon --puanlayan <ad>).")
    else:
        quality, by_category = quality_summary(results, scores)
        summary = speed.join(quality.round(2), how="left")
        by_category.round(2).to_csv(out_dir / "kategori.csv", encoding="utf-8")
        figures += [figure_name("kalite_kategori.png", args.dil), figure_name("hiz_kalite.png", args.dil)]
        plot_quality_by_category(by_category, colors, args.sekiller / figures[1], args.dil)
        plot_speed_vs_quality(speed, quality, colors, args.sekiller / figures[2], args.dil)
        agreement = rater_agreement(scores)
        print(f"Puanlayıcı uyumu: {agreement['ortak_cevap']} ortak cevap, ortalama fark "
              f"{agreement['ort_mutlak_fark']} puan, ≤1 puan farkı oranı {agreement['bir_puan_icinde']}")
        conflicts = disagreements(scores, results)
        conflicts.to_csv(out_dir / "uzlasma.csv", index=False, encoding="utf-8")
        if len(conflicts):
            print(f"! {len(conflicts)} ölçütte 2+ puan fark var, konuşup uzlaşın: {out_dir / 'uzlasma.csv'}")
        if scores["puanlayan"].nunique() < 2:
            print("! Tek puanlayıcı var; #22 en az 2 kişi istiyor.")
    summary.round(3).to_csv(out_dir / "ozet.csv", encoding="utf-8")
    print()
    print(summary.round(2).to_markdown() if _has_tabulate() else summary.round(2).to_string())
    print(f"\nTablolar: {out_dir}\nGrafikler: {', '.join(str(args.sekiller / f) for f in figures)}")
    return 0


def _has_tabulate() -> bool:
    try:
        import tabulate  # noqa: F401
    except ImportError:
        return False
    return True


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Model karşılaştırma: puanlama ve rapor (#22)")
    parser.add_argument("--sonuclar", type=Path, help=f"varsayılan {RESULTS_FILE.name}, --rag ile {RAG_RESULTS_FILE.name}")
    parser.add_argument("--rag", action="store_true", help="RAG açık/kapalı sonuçları (#23); komuttan önce yazılır")
    sub = parser.add_subparsers(dest="komut", required=True)
    p = sub.add_parser("sablon", help="kör puanlama dosyası oluştur")
    p.add_argument("--puanlayan", required=True, help="adınız; dosya eval/puanlama/<ad>.csv olur (--rag: puanlama_rag/)")
    p.add_argument("--uzerine-yaz", action="store_true")
    p.add_argument("--puanlar", type=Path, help="puanlama klasörü")
    p.set_defaults(func=cmd_sablon)
    p = sub.add_parser("rapor", help="özet tablolar ve grafikler")
    p.add_argument("--puanlar", type=Path, help="puanlama klasörü")
    p.add_argument("--sekiller", type=Path, default=FIGURES_DIR)
    p.add_argument("--dil", choices=sorted(CHART_TEXT), default="tr",
                   help="grafik dili; en: İngilizce rapor için <ad>_en.png (#32)")
    p.set_defaults(func=cmd_rapor)
    p = sub.add_parser("form", help="(--rag) kör puanlama için Google Forms betiği üret")
    p.add_argument("--cikti", type=Path, default=FORM_SCRIPT)
    p.set_defaults(func=cmd_form)
    p = sub.add_parser("formdan", help="(--rag) Google Forms yanıtlarını (CSV) puanlama dosyalarına çevir")
    p.add_argument("yanitlar", type=Path, help="Forms > Yanıtlar > Yanıtları indir (.csv)")
    p.add_argument("--puanlar", type=Path, help="puanlama klasörü")
    p.add_argument("--uzerine-yaz", action="store_true")
    p.set_defaults(func=cmd_formdan)
    args = parser.parse_args(argv)
    args.sonuclar = args.sonuclar or (RAG_RESULTS_FILE if args.rag else RESULTS_FILE)
    if hasattr(args, "puanlar"):
        args.puanlar = args.puanlar or (RAG_SCORES_DIR if args.rag else SCORES_DIR)
    if not args.sonuclar.exists():
        print(f"{args.sonuclar} yok; önce: python eval/run_eval.py", file=sys.stderr)
        return 1
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
