"""matplotlib によるグラフ生成（PNGバイナリで返却）."""

from __future__ import annotations

import io
import logging
from typing import TypedDict

import matplotlib

# サーバー/CLI実行向けの非対話バックエンド
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from analyzer import KPI_LABELS_JA, KPI_UNITS, KpiResult

logger = logging.getLogger(__name__)

# 日本語フォント候補（Windows / macOS / Linux）
_FONT_CANDIDATES = ["Yu Gothic", "MS Gothic", "Meiryo", "Hiragino Sans", "Noto Sans CJK JP"]
plt.rcParams["font.family"] = _FONT_CANDIDATES
plt.rcParams["axes.unicode_minus"] = False

# 色定義（製造業トーン）
COLOR_BRAND = "#1a3a5c"   # 紺
COLOR_GOOD = "#2e7d32"    # 緑
COLOR_BAD = "#c62828"     # 赤
COLOR_GRAY = "#6c757d"


class ChartImages(TypedDict):
    """生成されたチャート画像のバイナリ集合."""

    comparison: bytes
    improvement: bytes
    monthly_trends: dict[str, bytes]


def render_all(
    kpi_results: dict[str, KpiResult],
    before: pd.DataFrame,
    after: pd.DataFrame,
) -> ChartImages:
    """全グラフをまとめて生成する.

    Args:
        kpi_results: analyze() の "kpis"
        before: 導入前データ
        after: 導入後データ

    Returns:
        ChartImages
    """
    return ChartImages(
        comparison=render_comparison_bar(kpi_results),
        improvement=render_improvement_summary(kpi_results),
        monthly_trends=render_all_monthly_trends(before, after),
    )


def render_comparison_bar(kpi_results: dict[str, KpiResult]) -> bytes:
    """前後比較棒グラフ（横並び・全KPI 1枚）.

    改善したKPIは緑、悪化は赤で枠を色分け。
    異なる単位を含むため、各KPIで before=100% に正規化して表示。

    Args:
        kpi_results: 各KPIの集計結果

    Returns:
        PNGバイナリ
    """
    labels = [KPI_LABELS_JA[k] for k in kpi_results]
    before_norm = [100.0] * len(kpi_results)
    after_norm = [
        (r["after_mean"] / r["before_mean"] * 100) if r["before_mean"] != 0 else 0
        for r in kpi_results.values()
    ]
    edge_colors = [COLOR_GOOD if r["is_improved"] else COLOR_BAD for r in kpi_results.values()]

    x = range(len(labels))
    width = 0.38

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar([i - width / 2 for i in x], before_norm, width, label="導入前", color=COLOR_GRAY)
    bars_after = ax.bar(
        [i + width / 2 for i in x],
        after_norm,
        width,
        label="導入後",
        color=COLOR_BRAND,
    )
    for bar, edge in zip(bars_after, edge_colors):
        bar.set_edgecolor(edge)
        bar.set_linewidth(2.5)

    ax.axhline(100, color="black", linewidth=0.6, linestyle="--", alpha=0.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=15, ha="right")
    ax.set_ylabel("導入前を100%とした相対値")
    ax.set_title("KPI 前後比較（緑枠=改善 / 赤枠=悪化）")
    ax.legend(loc="upper right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()

    return _fig_to_png(fig)


def render_improvement_summary(kpi_results: dict[str, KpiResult]) -> bytes:
    """改善率サマリー横棒グラフ.

    Args:
        kpi_results: 各KPIの集計結果

    Returns:
        PNGバイナリ
    """
    items = list(kpi_results.items())
    items.sort(key=lambda x: x[1]["improvement_rate"])
    labels = [KPI_LABELS_JA[k] for k, _ in items]
    rates = [r["improvement_rate"] for _, r in items]
    colors = [COLOR_GOOD if r > 0 else COLOR_BAD for r in rates]

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.barh(labels, rates, color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("改善率（%）")
    ax.set_title("KPI 改善率サマリー")
    ax.spines[["top", "right"]].set_visible(False)

    # 数値ラベル
    for i, v in enumerate(rates):
        ax.text(
            v + (0.5 if v >= 0 else -0.5),
            i,
            f"{v:+.1f}%",
            va="center",
            ha="left" if v >= 0 else "right",
            fontsize=9,
        )

    fig.tight_layout()
    return _fig_to_png(fig)


def render_all_monthly_trends(before: pd.DataFrame, after: pd.DataFrame) -> dict[str, bytes]:
    """全KPIの月次トレンドを個別生成.

    Args:
        before: 導入前データ
        after: 導入後データ

    Returns:
        {KPI名: PNGバイナリ}
    """
    out: dict[str, bytes] = {}
    for kpi in KPI_LABELS_JA:
        out[kpi] = render_monthly_trend(kpi, before, after)
    return out


def render_monthly_trend(kpi: str, before: pd.DataFrame, after: pd.DataFrame) -> bytes:
    """指定KPIの月次トレンド折れ線グラフ.

    Args:
        kpi: KPI識別子
        before: 導入前データ
        after: 導入後データ

    Returns:
        PNGバイナリ
    """
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(before["year_month"], before[kpi], marker="o", label="導入前", color=COLOR_GRAY, linewidth=2)
    ax.plot(after["year_month"], after[kpi], marker="o", label="導入後", color=COLOR_BRAND, linewidth=2)
    ax.set_title(f"{KPI_LABELS_JA[kpi]} 月次トレンド ({KPI_UNITS[kpi]})")
    ax.set_xlabel("年月")
    ax.set_ylabel(f"{KPI_LABELS_JA[kpi]} ({KPI_UNITS[kpi]})")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return _fig_to_png(fig)


def _fig_to_png(fig: plt.Figure) -> bytes:
    """matplotlib Figure を PNG バイナリへ.

    Args:
        fig: matplotlib Figure

    Returns:
        PNGバイナリ
    """
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()
