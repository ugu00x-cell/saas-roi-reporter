"""CSV読み込みとバリデーション.

before.csv / after.csv を読み、列存在チェック・型チェック・欠損検出を行う。
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS: tuple[str, ...] = (
    "year_month",
    "delivery_rate",
    "plan_achievement",
    "choko_tei_count",
    "inventory_turnover",
    "overtime_hours",
    "lead_time_days",
)
NUMERIC_COLUMNS: tuple[str, ...] = REQUIRED_COLUMNS[1:]  # year_month 以外


def load_csv(path: Path) -> pd.DataFrame:
    """CSVを読み込み、バリデーションする.

    Args:
        path: CSVファイルのパス

    Returns:
        年月昇順ソート済みのDataFrame

    Raises:
        FileNotFoundError: ファイルが存在しない
        ValueError: 必須カラム不足、型不正、データ0件
    """
    if not path.exists():
        raise FileNotFoundError(f"CSVが見つかりません: {path}")

    df = pd.read_csv(path, encoding="utf-8")
    _validate_columns(df, path)
    df = _coerce_numeric(df)
    _warn_missing_values(df, path)

    if df.empty:
        raise ValueError(f"データが0件です: {path}")

    df = df.sort_values("year_month").reset_index(drop=True)
    logger.info("読込完了: %s (%d 行)", path, len(df))
    return df


def _validate_columns(df: pd.DataFrame, path: Path) -> None:
    """必須カラム存在をチェック.

    Args:
        df: 検査対象
        path: パス（エラー文用）

    Raises:
        ValueError: 必須カラム不足
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"必須カラム不足 ({path.name}): {missing}")


def _coerce_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """数値カラムを float へ変換.

    Args:
        df: 検査対象

    Returns:
        変換後の DataFrame

    Raises:
        ValueError: 変換不能なデータがある場合
    """
    for col in NUMERIC_COLUMNS:
        try:
            df[col] = pd.to_numeric(df[col], errors="raise")
        except (ValueError, TypeError) as e:
            raise ValueError(f"カラム {col} が数値変換できません: {e}") from e
    return df


def _warn_missing_values(df: pd.DataFrame, path: Path) -> None:
    """欠損値があれば警告する.

    Args:
        df: 検査対象
        path: パス（警告文用）
    """
    missing_counts = df.isna().sum()
    missing_cols = missing_counts[missing_counts > 0]
    if not missing_cols.empty:
        logger.warning(
            "欠損値検出 (%s): %s",
            path.name,
            dict(missing_cols),
        )


def check_period_alignment(before: pd.DataFrame, after: pd.DataFrame) -> None:
    """before/after の期間長が一致するか警告する.

    Args:
        before: 導入前データ
        after: 導入後データ
    """
    if len(before) != len(after):
        logger.warning(
            "期間長不一致: before=%d ヶ月 / after=%d ヶ月（比較精度に影響する可能性）",
            len(before),
            len(after),
        )
