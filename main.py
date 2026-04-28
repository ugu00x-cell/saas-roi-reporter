"""SaaS導入効果測定レポート CLI エントリポイント.

例:
    python main.py --before sample_data/before.csv --after sample_data/after.csv
    python main.py --before b.csv --after a.csv --company "株式会社〇〇" --output out/r.pdf
    python main.py --before b.csv --after a.csv --weight delivery_rate=0.4 plan_achievement=0.3
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import analyzer
import loader
import reporter
import visualizer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def parse_weights(items: list[str] | None) -> dict[str, float] | None:
    """--weight key=value ... をパースする.

    Args:
        items: ["delivery_rate=0.4", "plan_achievement=0.3", ...]

    Returns:
        パース結果。指定なしなら None
    """
    if not items:
        return None
    weights: dict[str, float] = {}
    for it in items:
        if "=" not in it:
            raise ValueError(f"--weight は key=value 形式で指定してください: {it!r}")
        key, val = it.split("=", 1)
        try:
            weights[key.strip()] = float(val)
        except ValueError as e:
            raise ValueError(f"重み {it!r} を数値変換できません: {e}") from e
    return weights


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """CLI 引数をパースする.

    Args:
        argv: 引数リスト（テスト用）

    Returns:
        Namespace
    """
    p = argparse.ArgumentParser(
        description="SaaS導入効果測定レポート自動生成ツール",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python main.py --before sample_data/before.csv --after sample_data/after.csv
  python main.py --before b.csv --after a.csv --company "株式会社〇〇製作所"
  python main.py --before b.csv --after a.csv --weight delivery_rate=0.4
        """.strip(),
    )
    p.add_argument("--before", type=Path, required=True, help="導入前CSV")
    p.add_argument("--after", type=Path, required=True, help="導入後CSV")
    p.add_argument(
        "--company",
        type=str,
        default="株式会社サンプル製作所",
        help="表紙に記載する会社名",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=Path("output/report.pdf"),
        help="PDF出力先（既定: output/report.pdf）",
    )
    p.add_argument(
        "--weight",
        nargs="+",
        metavar="KEY=VALUE",
        help="KPI重み上書き（例: delivery_rate=0.4 plan_achievement=0.3）",
    )
    return p.parse_args(argv)


def run(args: argparse.Namespace) -> Path:
    """パイプラインを実行する.

    Args:
        args: パース済みCLI引数

    Returns:
        生成PDFのパス
    """
    logger.info("=== SaaS ROI Reporter 開始 ===")
    weights = parse_weights(args.weight)

    before_df = loader.load_csv(args.before)
    after_df = loader.load_csv(args.after)
    loader.check_period_alignment(before_df, after_df)

    analysis = analyzer.analyze(before_df, after_df, weights=weights)
    logger.info("総合改善スコア: %+.2f%%", analysis["overall_score"])

    chart_images = visualizer.render_all(analysis["kpis"], before_df, after_df)
    pdf_path = reporter.generate_pdf(
        output_path=args.output,
        company=args.company,
        analysis=analysis,
        chart_images=chart_images,
        before=before_df,
        after=after_df,
    )

    logger.info("=== 完了: %s ===", pdf_path)
    return pdf_path


def main(argv: list[str] | None = None) -> int:
    """CLIエントリポイント.

    Returns:
        終了コード（0=正常 / 1=エラー）
    """
    try:
        args = _parse_args(argv)
        run(args)
        return 0
    except (FileNotFoundError, ValueError) as e:
        logger.error("実行失敗: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
