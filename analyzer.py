"""KPI集計・改善率計算・総合スコア算出."""

from __future__ import annotations

import logging
from typing import TypedDict

import pandas as pd

logger = logging.getLogger(__name__)

# ============================================================
# KPI 定義
# ============================================================
# 改善方向 — "up": 増加が改善 / "down": 減少が改善
KPI_DIRECTIONS: dict[str, str] = {
    "delivery_rate": "up",
    "plan_achievement": "up",
    "choko_tei_count": "down",
    "inventory_turnover": "up",
    "overtime_hours": "down",
    "lead_time_days": "down",
}

KPI_LABELS_JA: dict[str, str] = {
    "delivery_rate": "納期遵守率",
    "plan_achievement": "計画達成率",
    "choko_tei_count": "チョコ停回数",
    "inventory_turnover": "在庫回転率",
    "overtime_hours": "残業時間",
    "lead_time_days": "リードタイム",
}

KPI_UNITS: dict[str, str] = {
    "delivery_rate": "%",
    "plan_achievement": "%",
    "choko_tei_count": "回/月",
    "inventory_turnover": "回/月",
    "overtime_hours": "時間/月",
    "lead_time_days": "日",
}

# 総合スコア用デフォルト重み（合計1.0）
DEFAULT_WEIGHTS: dict[str, float] = {
    "delivery_rate": 0.30,
    "plan_achievement": 0.25,
    "choko_tei_count": 0.20,
    "inventory_turnover": 0.10,
    "overtime_hours": 0.10,
    "lead_time_days": 0.05,
}


class KpiResult(TypedDict):
    """1KPIの集計結果."""

    label_ja: str
    unit: str
    direction: str
    before_mean: float
    after_mean: float
    change_rate: float          # (after - before) / before * 100
    improvement_rate: float     # 改善方向を考慮した正味改善率
    is_improved: bool


def analyze(
    before: pd.DataFrame,
    after: pd.DataFrame,
    weights: dict[str, float] | None = None,
) -> dict:
    """全KPIを集計し、総合スコアを返す.

    Args:
        before: 導入前データ
        after: 導入後データ
        weights: 総合スコア用重み（None なら DEFAULT_WEIGHTS）

    Returns:
        {
            "kpis": {kpi名: KpiResult, ...},
            "overall_score": float,
            "weights": dict,
            "before_period": (start, end),
            "after_period": (start, end),
        }
    """
    weights = _resolve_weights(weights)
    kpi_results: dict[str, KpiResult] = {}

    for kpi in KPI_DIRECTIONS:
        kpi_results[kpi] = _analyze_one(kpi, before, after)

    overall_score = _compute_overall_score(kpi_results, weights)

    return {
        "kpis": kpi_results,
        "overall_score": round(overall_score, 2),
        "weights": weights,
        "before_period": (before["year_month"].iloc[0], before["year_month"].iloc[-1]),
        "after_period": (after["year_month"].iloc[0], after["year_month"].iloc[-1]),
    }


def _analyze_one(kpi: str, before: pd.DataFrame, after: pd.DataFrame) -> KpiResult:
    """1KPIの集計.

    Args:
        kpi: KPI識別子
        before: 導入前データ
        after: 導入後データ

    Returns:
        KpiResult
    """
    before_mean = float(before[kpi].mean())
    after_mean = float(after[kpi].mean())
    direction = KPI_DIRECTIONS[kpi]

    if before_mean == 0:
        change_rate = 0.0
        logger.warning("KPI %s の before_mean=0 のため変化率0扱い", kpi)
    else:
        change_rate = (after_mean - before_mean) / before_mean * 100

    # "down" の場合は符号反転して "改善は正" を意味する正味改善率に
    improvement_rate = change_rate if direction == "up" else -change_rate
    is_improved = improvement_rate > 0

    return KpiResult(
        label_ja=KPI_LABELS_JA[kpi],
        unit=KPI_UNITS[kpi],
        direction=direction,
        before_mean=round(before_mean, 2),
        after_mean=round(after_mean, 2),
        change_rate=round(change_rate, 2),
        improvement_rate=round(improvement_rate, 2),
        is_improved=is_improved,
    )


def _compute_overall_score(
    kpi_results: dict[str, KpiResult], weights: dict[str, float]
) -> float:
    """総合スコア（重み付き平均改善率）を計算.

    Args:
        kpi_results: 各KPI結果
        weights: 重み

    Returns:
        総合スコア（%）
    """
    total = 0.0
    weight_sum = 0.0
    for kpi, w in weights.items():
        if kpi not in kpi_results:
            continue
        total += kpi_results[kpi]["improvement_rate"] * w
        weight_sum += w
    if weight_sum == 0:
        return 0.0
    return total / weight_sum


def _resolve_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """重みを正規化する.

    Args:
        weights: ユーザー指定の重み（None or 部分指定）

    Returns:
        全KPIに対する重み（合計1.0）
    """
    if not weights:
        return DEFAULT_WEIGHTS.copy()
    # ユーザー指定キーを採用、未指定はデフォルトを補完
    merged = DEFAULT_WEIGHTS.copy()
    for k, v in weights.items():
        if k not in DEFAULT_WEIGHTS:
            logger.warning("未知のKPIキー %r の重み指定は無視", k)
            continue
        merged[k] = float(v)
    # 正規化（合計1.0に）
    total = sum(merged.values())
    if total <= 0:
        return DEFAULT_WEIGHTS.copy()
    return {k: round(v / total, 4) for k, v in merged.items()}


def top_improvements(kpi_results: dict[str, KpiResult], n: int = 3) -> list[tuple[str, KpiResult]]:
    """改善率の高い順にトップNを返す.

    Args:
        kpi_results: 各KPI結果
        n: 返却件数

    Returns:
        [(kpi名, KpiResult), ...]
    """
    items = list(kpi_results.items())
    items.sort(key=lambda x: x[1]["improvement_rate"], reverse=True)
    return items[:n]
