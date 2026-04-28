"""reporter.py のテスト.

実際にPDFを生成して、ファイルが作成されPDFマジックバイトが含まれることを確認する。
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from analyzer import analyze
from reporter import generate_pdf
from visualizer import render_all

PDF_MAGIC = b"%PDF-"


# ============================================================
# 正常系
# ============================================================
class TestNormal:
    """正常系."""

    @pytest.mark.pdf
    def test_generate_pdf_creates_file(
        self,
        tmp_path: Path,
        sample_before_df: pd.DataFrame,
        sample_after_df: pd.DataFrame,
    ) -> None:
        """PDFファイルが生成され、PDFマジックバイトを含むこと."""
        analysis = analyze(sample_before_df, sample_after_df)
        chart_images = render_all(analysis["kpis"], sample_before_df, sample_after_df)

        out = tmp_path / "report.pdf"
        result_path = generate_pdf(
            output_path=out,
            company="株式会社テスト",
            analysis=analysis,
            chart_images=chart_images,
            before=sample_before_df,
            after=sample_after_df,
        )

        assert result_path.exists()
        assert result_path.stat().st_size > 5000
        with result_path.open("rb") as f:
            assert f.read(5) == PDF_MAGIC

    @pytest.mark.pdf
    def test_generate_pdf_with_japanese_company(
        self,
        tmp_path: Path,
        sample_before_df: pd.DataFrame,
        sample_after_df: pd.DataFrame,
    ) -> None:
        """日本語の会社名でも問題なく生成されること."""
        analysis = analyze(sample_before_df, sample_after_df)
        chart_images = render_all(analysis["kpis"], sample_before_df, sample_after_df)
        out = tmp_path / "jp.pdf"
        generate_pdf(
            output_path=out,
            company="株式会社〇〇製作所",
            analysis=analysis,
            chart_images=chart_images,
            before=sample_before_df,
            after=sample_after_df,
        )
        assert out.exists()


# ============================================================
# 異常系
# ============================================================
class TestAbnormal:
    """異常系."""

    @pytest.mark.pdf
    def test_creates_parent_dir_if_not_exists(
        self,
        tmp_path: Path,
        sample_before_df: pd.DataFrame,
        sample_after_df: pd.DataFrame,
    ) -> None:
        """出力先の親ディレクトリが無くても自動作成されること."""
        analysis = analyze(sample_before_df, sample_after_df)
        chart_images = render_all(analysis["kpis"], sample_before_df, sample_after_df)
        out = tmp_path / "deep" / "nested" / "report.pdf"
        generate_pdf(
            output_path=out,
            company="X",
            analysis=analysis,
            chart_images=chart_images,
            before=sample_before_df,
            after=sample_after_df,
        )
        assert out.exists()


# ============================================================
# 境界値
# ============================================================
class TestBoundary:
    """境界値."""

    @pytest.mark.pdf
    def test_minimum_data_one_month_each(
        self,
        tmp_path: Path,
    ) -> None:
        """各期間1ヶ月ずつでもPDF生成できること."""
        before = pd.DataFrame({
            "year_month": ["2025-01"],
            "delivery_rate": [70.0],
            "plan_achievement": [65.0],
            "choko_tei_count": [100.0],
            "inventory_turnover": [4.0],
            "overtime_hours": [40.0],
            "lead_time_days": [13.0],
        })
        after = pd.DataFrame({
            "year_month": ["2025-07"],
            "delivery_rate": [85.0],
            "plan_achievement": [82.0],
            "choko_tei_count": [70.0],
            "inventory_turnover": [5.0],
            "overtime_hours": [30.0],
            "lead_time_days": [10.0],
        })
        analysis = analyze(before, after)
        chart_images = render_all(analysis["kpis"], before, after)
        out = tmp_path / "min.pdf"
        generate_pdf(
            output_path=out,
            company="Mini",
            analysis=analysis,
            chart_images=chart_images,
            before=before,
            after=after,
        )
        assert out.exists()
