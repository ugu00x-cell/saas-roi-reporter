"""visualizer.py のテスト.

PNG バイナリのマジックバイト確認とサイズ確認のみで、
画像内容そのものはチェックしない（matplotlib出力は環境依存のため）。
"""

from __future__ import annotations

import pandas as pd

from analyzer import analyze
from visualizer import (
    render_all,
    render_comparison_bar,
    render_improvement_summary,
    render_monthly_trend,
)

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


# ============================================================
# 正常系
# ============================================================
class TestNormal:
    """正常系."""

    def test_comparison_bar_returns_png(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """前後比較棒グラフが PNG バイナリを返すこと."""
        result = analyze(sample_before_df, sample_after_df)
        png = render_comparison_bar(result["kpis"])
        assert png.startswith(PNG_MAGIC)
        assert len(png) > 1000  # ある程度のサイズがある

    def test_improvement_summary_returns_png(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """改善率サマリーが PNG バイナリを返すこと."""
        result = analyze(sample_before_df, sample_after_df)
        png = render_improvement_summary(result["kpis"])
        assert png.startswith(PNG_MAGIC)


# ============================================================
# 異常系
# ============================================================
class TestAbnormal:
    """異常系."""

    def test_render_with_empty_dict_does_not_crash(self) -> None:
        """空のKPI辞書でもエラーなく PNG を返す（タイトルのみ表示）."""
        png = render_improvement_summary({})
        assert png.startswith(PNG_MAGIC)

    def test_monthly_trend_with_unknown_kpi_raises(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """存在しないKPIを指定すると KeyError."""
        try:
            render_monthly_trend("nonexistent", sample_before_df, sample_after_df)
            assert False, "KeyError が出るべき"
        except KeyError:
            pass


# ============================================================
# 境界値
# ============================================================
class TestBoundary:
    """境界値."""

    def test_render_all_returns_complete_set(
        self, sample_before_df: pd.DataFrame, sample_after_df: pd.DataFrame
    ) -> None:
        """render_all が comparison/improvement/monthly_trends 全て返すこと."""
        result = analyze(sample_before_df, sample_after_df)
        images = render_all(result["kpis"], sample_before_df, sample_after_df)
        assert "comparison" in images
        assert "improvement" in images
        assert "monthly_trends" in images
        assert len(images["monthly_trends"]) == 6  # 全KPI分
        for png in images["monthly_trends"].values():
            assert png.startswith(PNG_MAGIC)
