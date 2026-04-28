"""analyzer.py のテスト."""

from __future__ import annotations

import pandas as pd

from analyzer import (
    DEFAULT_WEIGHTS,
    KPI_DIRECTIONS,
    analyze,
    top_improvements,
)


# ============================================================
# 正常系
# ============================================================
class TestNormal:
    """正常系."""

    def test_analyze_returns_all_kpis(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """全KPIが集計されること."""
        result = analyze(sample_before_df, sample_after_df)
        assert set(result["kpis"].keys()) == set(KPI_DIRECTIONS.keys())

    def test_delivery_rate_improvement_is_positive(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """納期遵守率の改善率が正であること（fixtureが改善ケース）."""
        result = analyze(sample_before_df, sample_after_df)
        delivery = result["kpis"]["delivery_rate"]
        assert delivery["is_improved"] is True
        assert delivery["improvement_rate"] > 0

    def test_choko_tei_decrease_is_improvement(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """チョコ停回数（down方向）の減少が改善として扱われること."""
        result = analyze(sample_before_df, sample_after_df)
        choko = result["kpis"]["choko_tei_count"]
        # before mean=90, after mean=70, change_rate=-22%だが improvement=+22%
        assert choko["change_rate"] < 0
        assert choko["improvement_rate"] > 0
        assert choko["is_improved"] is True


# ============================================================
# 異常系
# ============================================================
class TestAbnormal:
    """異常系."""

    def test_zero_before_mean_handled(self) -> None:
        """before_mean=0 の場合、change_rate が 0 になりエラーにならないこと."""
        before = pd.DataFrame({
            "year_month": ["2025-01"],
            "delivery_rate": [0.0],
            "plan_achievement": [50.0],
            "choko_tei_count": [10.0],
            "inventory_turnover": [3.0],
            "overtime_hours": [20.0],
            "lead_time_days": [5.0],
        })
        after = before.copy()
        after["year_month"] = ["2025-07"]
        after["delivery_rate"] = [10.0]
        result = analyze(before, after)
        assert result["kpis"]["delivery_rate"]["change_rate"] == 0.0

    def test_unknown_weight_key_ignored(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """未知のKPIキーが無視されること."""
        result = analyze(
            sample_before_df, sample_after_df, weights={"nonexistent_kpi": 0.5}
        )
        # 未知キーは無視されるので、結果は正常に出る
        assert "kpis" in result
        assert result["overall_score"] is not None


# ============================================================
# 境界値・補助関数
# ============================================================
class TestBoundary:
    """境界値・補助関数."""

    def test_default_weights_sum_to_one(self) -> None:
        """デフォルト重みの合計が1.0であること."""
        assert abs(sum(DEFAULT_WEIGHTS.values()) - 1.0) < 1e-9

    def test_top_improvements_returns_n(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """top_improvements が指定件数を返すこと."""
        result = analyze(sample_before_df, sample_after_df)
        top = top_improvements(result["kpis"], n=3)
        assert len(top) == 3
        # 改善率の降順
        rates = [r[1]["improvement_rate"] for r in top]
        assert rates == sorted(rates, reverse=True)


def test_overall_score_is_positive_for_improving_data(
    sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
) -> None:
    """全体的に改善しているデータで総合スコアが正であること."""
    result = analyze(sample_before_df, sample_after_df)
    assert result["overall_score"] > 0
