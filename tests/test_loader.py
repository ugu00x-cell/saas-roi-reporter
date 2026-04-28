"""loader.py のテスト."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from loader import check_period_alignment, load_csv


# ============================================================
# 正常系
# ============================================================
class TestNormal:
    """正常系."""

    def test_load_basic(self, sample_csv: Path) -> None:
        """正しいCSVが読めること."""
        df = load_csv(sample_csv)
        assert len(df) == 3
        assert "delivery_rate" in df.columns

    def test_sorted_by_year_month(self, tmp_path: Path) -> None:
        """year_month で昇順ソートされること."""
        p = tmp_path / "t.csv"
        p.write_text(
            "year_month,delivery_rate,plan_achievement,choko_tei_count,"
            "inventory_turnover,overtime_hours,lead_time_days\n"
            "2025-03,1,1,1,1,1,1\n"
            "2025-01,1,1,1,1,1,1\n"
            "2025-02,1,1,1,1,1,1\n",
            encoding="utf-8",
        )
        df = load_csv(p)
        assert list(df["year_month"]) == ["2025-01", "2025-02", "2025-03"]


# ============================================================
# 異常系
# ============================================================
class TestAbnormal:
    """異常系."""

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        """存在しないファイルは FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            load_csv(tmp_path / "nope.csv")

    def test_missing_columns_raises(self, tmp_path: Path) -> None:
        """必須カラム不足で ValueError."""
        p = tmp_path / "bad.csv"
        p.write_text("foo,bar\n1,2\n", encoding="utf-8")
        with pytest.raises(ValueError, match="必須カラム不足"):
            load_csv(p)

    def test_non_numeric_raises(self, tmp_path: Path) -> None:
        """数値カラムに文字列があると ValueError."""
        p = tmp_path / "bad.csv"
        p.write_text(
            "year_month,delivery_rate,plan_achievement,choko_tei_count,"
            "inventory_turnover,overtime_hours,lead_time_days\n"
            "2025-01,abc,1,1,1,1,1\n",
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="数値変換できません"):
            load_csv(p)


# ============================================================
# 境界値
# ============================================================
class TestBoundary:
    """境界値."""

    def test_empty_data_raises(self, tmp_path: Path) -> None:
        """データ0件で ValueError."""
        p = tmp_path / "empty.csv"
        p.write_text(
            "year_month,delivery_rate,plan_achievement,choko_tei_count,"
            "inventory_turnover,overtime_hours,lead_time_days\n",
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="データが0件"):
            load_csv(p)


# ============================================================
# 期間チェック
# ============================================================
def test_check_period_alignment_warns_on_mismatch(caplog) -> None:
    """期間長不一致でログ警告が出ること."""
    before = pd.DataFrame({"year_month": ["2025-01", "2025-02"]})
    after = pd.DataFrame({"year_month": ["2025-07", "2025-08", "2025-09"]})
    with caplog.at_level("WARNING"):
        check_period_alignment(before, after)
    assert "期間長不一致" in caplog.text
