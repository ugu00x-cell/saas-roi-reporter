"""reportlab による PDF レポート生成.

WeasyPrint の代替として、純Pythonで動く reportlab を採用。
GTK3 等の外部ランタイム不要で Windows でも問題なく動く。
"""

from __future__ import annotations

import io
import logging
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from analyzer import KPI_LABELS_JA, KPI_UNITS, KpiResult, top_improvements
from visualizer import ChartImages

logger = logging.getLogger(__name__)

# ============================================================
# フォント登録（日本語）
# ============================================================
# HeiseiKakuGo-W5: reportlab 同梱の CID フォント。Windows/macOS/Linux 共通で動作
_FONT_NAME = "HeiseiKakuGo-W5"
pdfmetrics.registerFont(UnicodeCIDFont(_FONT_NAME))

# ============================================================
# カラー
# ============================================================
COLOR_BRAND = colors.HexColor("#1a3a5c")
COLOR_BG_LIGHT = colors.HexColor("#eef2f7")
COLOR_GOOD = colors.HexColor("#2e7d32")
COLOR_BAD = colors.HexColor("#c62828")
COLOR_GRAY = colors.HexColor("#6c757d")


def _make_styles() -> dict:
    """日本語対応スタイル一式を返す.

    Returns:
        スタイル辞書
    """
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName=_FONT_NAME,
            fontSize=24,
            textColor=COLOR_BRAND,
            alignment=TA_CENTER,
            spaceAfter=20,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName=_FONT_NAME,
            fontSize=16,
            textColor=COLOR_BRAND,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName=_FONT_NAME,
            fontSize=13,
            textColor=COLOR_BRAND,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName=_FONT_NAME,
            fontSize=10,
            leading=15,
        ),
        "score": ParagraphStyle(
            "Score",
            fontName=_FONT_NAME,
            fontSize=42,
            textColor=COLOR_BRAND,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "caption": ParagraphStyle(
            "Caption",
            fontName=_FONT_NAME,
            fontSize=9,
            textColor=COLOR_GRAY,
            alignment=TA_LEFT,
        ),
    }
    return styles


def generate_pdf(
    output_path: Path,
    company: str,
    analysis: dict,
    chart_images: ChartImages,
    before: pd.DataFrame,
    after: pd.DataFrame,
) -> Path:
    """PDFレポートを生成する.

    Args:
        output_path: 出力先パス
        company: 会社名
        analysis: analyzer.analyze() の戻り値
        chart_images: visualizer.render_all() の戻り値
        before: 導入前データ
        after: 導入後データ

    Returns:
        出力したPDFのパス
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    styles = _make_styles()

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title=f"{company} SaaS導入効果レポート",
    )

    story: list = []
    story.extend(_build_cover(company, analysis, styles))
    story.append(PageBreak())
    story.extend(_build_summary(analysis, styles))
    story.append(PageBreak())
    story.extend(_build_kpi_detail(analysis, chart_images, styles))
    story.append(PageBreak())
    story.extend(_build_monthly_trends(chart_images, styles))
    story.append(PageBreak())
    story.extend(_build_appendix(before, after, styles))

    doc.build(story)
    logger.info("PDF出力完了: %s", output_path)
    return output_path


# ============================================================
# 各ページ構築
# ============================================================
def _build_cover(company: str, analysis: dict, styles: dict) -> list:
    """表紙."""
    elems: list = []
    elems.append(Spacer(1, 60 * mm))
    elems.append(Paragraph("SaaS導入効果測定レポート", styles["title"]))
    elems.append(Spacer(1, 5 * mm))
    elems.append(Paragraph(company, ParagraphStyle(
        "company",
        fontName=_FONT_NAME,
        fontSize=18,
        alignment=TA_CENTER,
        textColor=COLOR_BRAND,
    )))
    elems.append(Spacer(1, 30 * mm))

    before_p = analysis["before_period"]
    after_p = analysis["after_period"]
    period_text = (
        f"対象期間（導入前）: {before_p[0]} 〜 {before_p[1]}<br/>"
        f"対象期間（導入後）: {after_p[0]} 〜 {after_p[1]}<br/>"
        f"レポート生成日: {date.today():%Y-%m-%d}"
    )
    elems.append(Paragraph(period_text, ParagraphStyle(
        "period",
        fontName=_FONT_NAME,
        fontSize=11,
        alignment=TA_CENTER,
        leading=18,
    )))
    return elems


def _build_summary(analysis: dict, styles: dict) -> list:
    """エグゼクティブサマリー（1ページ）."""
    elems: list = [Paragraph("エグゼクティブサマリー", styles["h1"])]
    score = analysis["overall_score"]
    elems.append(Paragraph(f"総合改善スコア: {score:+.1f}%", styles["score"]))
    elems.append(Spacer(1, 6 * mm))

    # トップ3 KPI
    top3 = top_improvements(analysis["kpis"], n=3)
    elems.append(Paragraph("主要KPI改善ハイライト", styles["h2"]))
    for kpi, r in top3:
        rate = r["improvement_rate"]
        color_tag = "color='%s'" % (COLOR_GOOD if rate > 0 else COLOR_BAD).hexval()
        elems.append(Paragraph(
            f"・{r['label_ja']}: <b><font {color_tag}>{rate:+.1f}%</font></b> "
            f"（{r['before_mean']} → {r['after_mean']} {r['unit']}）",
            styles["body"],
        ))

    elems.append(Spacer(1, 8 * mm))
    elems.append(Paragraph("総評", styles["h2"]))
    elems.append(Paragraph(_make_summary_text(analysis), styles["body"]))
    return elems


def _make_summary_text(analysis: dict) -> str:
    """サマリー文章を自動生成.

    Args:
        analysis: analyze() の戻り値

    Returns:
        サマリー文章
    """
    top3 = top_improvements(analysis["kpis"], n=3)
    parts = [f"<b>{r['label_ja']}が{r['improvement_rate']:+.1f}%</b>" for _, r in top3]
    score = analysis["overall_score"]

    if score > 10:
        verdict = "本SaaS導入により大きな改善効果が確認できました。"
    elif score > 0:
        verdict = "本SaaS導入により改善傾向が見られます。"
    else:
        verdict = "本期間ではSaaS導入による明確な改善は確認できませんでした。"

    return (
        f"{verdict} 特に "
        + "、".join(parts)
        + f" 改善されており、総合改善スコアは {score:+.1f}% となりました。"
    )


def _build_kpi_detail(analysis: dict, chart_images: ChartImages, styles: dict) -> list:
    """KPI詳細ページ."""
    elems: list = [Paragraph("KPI 詳細分析", styles["h1"])]

    elems.append(Paragraph("前後比較", styles["h2"]))
    elems.append(_image_from_bytes(chart_images["comparison"], width=170 * mm))
    elems.append(Spacer(1, 4 * mm))

    elems.append(Paragraph("改善率サマリー", styles["h2"]))
    elems.append(_image_from_bytes(chart_images["improvement"], width=170 * mm))
    elems.append(PageBreak())

    elems.append(Paragraph("KPI 数値表", styles["h2"]))
    table_data = [["KPI", "導入前平均", "導入後平均", "改善率"]]
    for r in analysis["kpis"].values():
        rate_str = f"{r['improvement_rate']:+.1f}%"
        table_data.append([
            f"{r['label_ja']} ({r['unit']})",
            f"{r['before_mean']:.2f}",
            f"{r['after_mean']:.2f}",
            rate_str,
        ])

    table = Table(table_data, colWidths=[55 * mm, 35 * mm, 35 * mm, 35 * mm])
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_BRAND),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_BG_LIGHT]),
    ]
    # 改善率セルを色付け
    for i, r in enumerate(analysis["kpis"].values(), start=1):
        c = COLOR_GOOD if r["is_improved"] else COLOR_BAD
        style_cmds.append(("TEXTCOLOR", (3, i), (3, i), c))
    table.setStyle(TableStyle(style_cmds))
    elems.append(table)
    return elems


def _build_monthly_trends(chart_images: ChartImages, styles: dict) -> list:
    """月次トレンド（2ページ・3枚ずつ）."""
    elems: list = [Paragraph("月次トレンド", styles["h1"])]
    trends = chart_images["monthly_trends"]
    keys = list(trends.keys())

    for i, kpi in enumerate(keys):
        elems.append(KeepTogether([
            Paragraph(KPI_LABELS_JA[kpi], styles["h2"]),
            _image_from_bytes(trends[kpi], width=160 * mm),
            Spacer(1, 3 * mm),
        ]))
        # 3枚ごとに改ページ
        if (i + 1) % 3 == 0 and i < len(keys) - 1:
            elems.append(PageBreak())
    return elems


def _build_appendix(before: pd.DataFrame, after: pd.DataFrame, styles: dict) -> list:
    """付録（入力データ一覧）."""
    elems: list = [Paragraph("付録：入力データ", styles["h1"])]
    elems.append(Paragraph("導入前データ", styles["h2"]))
    elems.append(_df_to_table(before))
    elems.append(Spacer(1, 6 * mm))
    elems.append(Paragraph("導入後データ", styles["h2"]))
    elems.append(_df_to_table(after))
    return elems


def _df_to_table(df: pd.DataFrame) -> Table:
    """DataFrame を reportlab Table へ変換.

    Args:
        df: 変換対象

    Returns:
        Table
    """
    # 日本語ヘッダにマップ
    header = ["年月"] + [KPI_LABELS_JA.get(c, c) for c in df.columns if c != "year_month"]
    rows: list = [header]
    for _, row in df.iterrows():
        rows.append([str(row["year_month"])] + [
            f"{row[c]:.2f}" for c in df.columns if c != "year_month"
        ])

    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_BRAND),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_BG_LIGHT]),
    ]))
    return t


def _image_from_bytes(png_bytes: bytes, width: float) -> Image:
    """PNG バイナリから reportlab Image を生成（縦横比保持）.

    Args:
        png_bytes: PNG バイナリ
        width: 横幅（pt）

    Returns:
        Image
    """
    img = Image(io.BytesIO(png_bytes))
    aspect = img.imageHeight / float(img.imageWidth)
    img.drawWidth = width
    img.drawHeight = width * aspect
    return img
