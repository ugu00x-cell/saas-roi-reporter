"""pytest 共通フィクスチャ."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

# プロジェクトルートを sys.path へ追加（loader / analyzer などをインポート可能に）
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def sample_before_df() -> pd.DataFrame:
    """サンプルの導入前データ DataFrame."""
    return pd.DataFrame({
        "year_month": ["2025-01", "2025-02", "2025-03"],
        "delivery_rate": [75.0, 76.0, 74.0],
        "plan_achievement": [70.0, 71.0, 69.0],
        "choko_tei_count": [90.0, 88.0, 92.0],
        "inventory_turnover": [4.5, 4.4, 4.6],
        "overtime_hours": [38.0, 40.0, 36.0],
        "lead_time_days": [12.0, 13.0, 11.0],
    })


@pytest.fixture
def sample_after_df() -> pd.DataFrame:
    """サンプルの導入後データ DataFrame."""
    return pd.DataFrame({
        "year_month": ["2025-07", "2025-08", "2025-09"],
        "delivery_rate": [88.0, 89.0, 87.0],
        "plan_achievement": [84.0, 85.0, 83.0],
        "choko_tei_count": [70.0, 72.0, 68.0],
        "inventory_turnover": [5.2, 5.1, 5.3],
        "overtime_hours": [30.0, 31.0, 29.0],
        "lead_time_days": [10.0, 10.5, 9.5],
    })


@pytest.fixture
def sample_csv(tmp_path: Path, sample_before_df: pd.DataFrame) -> Path:
    """サンプル CSV を一時ディレクトリへ書き出し、パスを返す."""
    p = tmp_path / "sample.csv"
    sample_before_df.to_csv(p, index=False, encoding="utf-8")
    return p
