"""サンプルCSVを生成するスクリプト.

導入前3ヶ月（70-80%帯）と導入後3ヶ月（10-25%改善）の
2本の合成CSVを sample_data/ に出力する。

実行:
    python sample_data/generate_sample.py
"""

from __future__ import annotations

import csv
import logging
import random
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ============================================================
# 期間設定
# ============================================================
BEFORE_MONTHS = ["2025-04", "2025-05", "2025-06"]
AFTER_MONTHS = ["2025-10", "2025-11", "2025-12"]

# 各KPIの (mean, std) 定義 — 製造業現場の現実的なレンジ
BEFORE_PARAMS: dict[str, tuple[float, float]] = {
    "delivery_rate": (75.0, 3.0),       # 納期遵守率%
    "plan_achievement": (70.0, 4.0),    # 計画達成率%
    "choko_tei_count": (90.0, 8.0),     # チョコ停回数（多いほど悪）
    "inventory_turnover": (4.5, 0.4),   # 在庫回転率（多いほど良）
    "overtime_hours": (38.0, 4.0),      # 残業時間（多いほど悪）
    "lead_time_days": (12.0, 1.5),      # リードタイム日数（多いほど悪）
}

# 改善方向：正方向（上がるほど良い）/ 負方向（下がるほど良い）
AFTER_FACTORS: dict[str, float] = {
    "delivery_rate": 1.18,        # +18%（目標へ近づく）
    "plan_achievement": 1.20,     # +20%
    "choko_tei_count": 0.78,      # -22%（減少が改善）
    "inventory_turnover": 1.15,   # +15%
    "overtime_hours": 0.82,       # -18%
    "lead_time_days": 0.85,       # -15%
}


def _gen_value(mean: float, std: float, rng: random.Random) -> float:
    """正規分布で1値生成、負値は0にクリップ.

    Args:
        mean: 平均
        std: 標準偏差
        rng: 乱数生成器

    Returns:
        生成された値
    """
    val = rng.gauss(mean, std)
    return max(0.0, val)


def generate_rows(months: list[str], factors: dict[str, float] | None, seed: int) -> list[dict]:
    """指定期間のKPIレコードを生成する.

    Args:
        months: 月リスト（YYYY-MM）
        factors: 各KPIに乗じる係数（None なら BEFORE 相当）
        seed: 乱数シード

    Returns:
        辞書リスト
    """
    rng = random.Random(seed)
    rows: list[dict] = []

    for month in months:
        row = {"year_month": month}
        for kpi, (mean, std) in BEFORE_PARAMS.items():
            adj_mean = mean * (factors[kpi] if factors else 1.0)
            adj_std = std * 0.7 if factors else std  # 改善後は安定化
            value = _gen_value(adj_mean, adj_std, rng)
            row[kpi] = round(value, 2)
        rows.append(row)
    return rows


def write_csv(rows: list[dict], path: Path) -> None:
    """CSVを書き出す.

    Args:
        rows: 行データ
        path: 出力先パス
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "year_month",
        "delivery_rate",
        "plan_achievement",
        "choko_tei_count",
        "inventory_turnover",
        "overtime_hours",
        "lead_time_days",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    logger.info("出力: %s (%d 行)", path, len(rows))


def main() -> None:
    """before.csv / after.csv を生成する."""
    base = Path(__file__).parent

    before = generate_rows(BEFORE_MONTHS, factors=None, seed=42)
    after = generate_rows(AFTER_MONTHS, factors=AFTER_FACTORS, seed=43)

    write_csv(before, base / "before.csv")
    write_csv(after, base / "after.csv")
    logger.info("サンプルデータ生成完了")


if __name__ == "__main__":
    main()
