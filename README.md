# saas-roi-reporter

[![Tests](https://github.com/ugu00x-cell/saas-roi-reporter/actions/workflows/python-tests.yml/badge.svg)](https://github.com/ugu00x-cell/saas-roi-reporter/actions/workflows/python-tests.yml)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

製造業向けSaaSのCS担当が使う、**導入前後のKPI比較レポートを自動生成するCLIツール**です。
CSV2本（導入前・導入後）を入力するだけで、前後比較グラフ付きの **A4 PDFレポート** が出力されます。

## 背景

スカイディスクのような生産スケジューリングSaaSの CS（カスタマーサクセス）担当者は、
導入3ヶ月・6ヶ月・1年後のレビュー面談で、顧客に「どれだけ改善されたか」を可視化したレポートを
**Excel + PowerPoint で手作業作成**しているケースが少なくありません。

本ツールは、CS担当者の手作業を1コマンドで置き換えることを目的としています。

```
顧客から月次KPI CSVを受領 → before.csv / after.csv に整形 → python main.py 実行 → PDF納品
```

数十分かかる作業が**数秒**になります。

## 対応KPI

| KPI | 単位 | 改善方向 |
|-----|------|---------|
| 納期遵守率 | % | 増加が改善 |
| 計画達成率 | % | 増加が改善 |
| チョコ停回数 | 回/月 | 減少が改善 |
| 在庫回転率 | 回/月 | 増加が改善 |
| 残業時間 | 時間/月 | 減少が改善 |
| リードタイム | 日 | 減少が改善 |

各KPIは「改善方向」を内部で持っているので、**チョコ停・残業・リードタイムは "減少 = 改善" として正しく評価**されます。

総合スコアは6KPIの改善率を**重み付き平均**で算出。重みはCLIから上書き可能です。

## セットアップ

### 1. リポジトリ取得

```bash
git clone https://github.com/<your-account>/saas-roi-reporter.git
cd saas-roi-reporter
```

### 2. 仮想環境＆依存インストール

```bash
# uv 推奨（高速）
uv venv
.\.venv\Scripts\activate          # Windows PowerShell
# source .venv/bin/activate       # macOS / Linux
uv pip install -r requirements.txt

# pip でも可
# pip install -r requirements.txt
```

### 3. PDF生成エンジンについて

本ツールは **reportlab**（純Python）で PDF を生成します。
WeasyPrint と異なり **Windows での GTK3 ランタイム導入は不要** です。
日本語フォントは reportlab 同梱の `HeiseiKakuGo-W5` を使うため、追加フォント設定も要りません。

## 使い方

### サンプルデータで即試す

```bash
# 1. サンプルCSV生成（before.csv / after.csv が sample_data/ に出る）
python sample_data/generate_sample.py

# 2. レポート生成
python main.py --before sample_data/before.csv --after sample_data/after.csv
# → output/report.pdf が生成される
```

### 会社名・出力先を指定

```bash
python main.py \
  --before sample_data/before.csv \
  --after sample_data/after.csv \
  --company "株式会社〇〇製作所" \
  --output output/yamada_2026Q1.pdf
```

### 重みのカスタマイズ

KPIの重みを業界事情に合わせて上書きできます（合計1.0に自動正規化）：

```bash
python main.py \
  --before before.csv \
  --after after.csv \
  --weight delivery_rate=0.4 plan_achievement=0.3 choko_tei_count=0.3
```

### ヘルプ

```bash
python main.py --help
```

## 入力CSVフォーマット

```csv
year_month,delivery_rate,plan_achievement,choko_tei_count,inventory_turnover,overtime_hours,lead_time_days
2025-01,75.0,70.5,90,4.5,38.0,12.5
2025-02,76.5,71.0,88,4.6,37.0,12.0
2025-03,74.0,69.5,92,4.4,39.0,13.0
```

- `year_month` は `YYYY-MM` 形式
- 数値カラムは float または int
- `before.csv` と `after.csv` で**同じカラム構成**であること
- 期間長（行数）が一致しない場合は警告ログが出ますが処理は継続します

## 出力PDFの構成（5セクション）

1. **表紙**：会社名・対象期間・レポート生成日
2. **エグゼクティブサマリー**：総合改善スコア（大表示）+ 主要KPIトップ3 + 自動生成総評
3. **KPI詳細**：前後比較グラフ・改善率サマリー・数値表
4. **月次トレンド**：6KPI個別の月次推移折れ線グラフ
5. **付録**：入力データ全件のテーブル

## ディレクトリ構成

```
saas-roi-reporter/
├── main.py              # CLIエントリポイント
├── loader.py            # CSV読込・バリデーション
├── analyzer.py          # KPI集計・改善率計算
├── visualizer.py        # matplotlibによるグラフ生成
├── reporter.py          # reportlabによるPDF生成
├── sample_data/
│   ├── before.csv       # 合成サンプル（導入前）
│   ├── after.csv        # 合成サンプル（導入後）
│   └── generate_sample.py
├── output/              # PDF出力先（gitignore対象）
├── tests/               # pytest（正常系/異常系/境界値）
├── requirements.txt
├── pytest.ini
└── README.md
```

## テスト

```bash
pytest                         # 全テスト実行
pytest -m "not pdf"            # PDF生成を伴わない高速テストのみ
pytest --cov=. --cov-report=html
```

正常系・異常系・境界値カバレッジで設計しています。

## カスタマイズ

### 重みデフォルト値の変更

`analyzer.py` の `DEFAULT_WEIGHTS` を編集してください：

```python
DEFAULT_WEIGHTS = {
    "delivery_rate": 0.30,
    "plan_achievement": 0.25,
    "choko_tei_count": 0.20,
    "inventory_turnover": 0.10,
    "overtime_hours": 0.10,
    "lead_time_days": 0.05,
}
```

### PDFテンプレートの色味変更

`reporter.py` の以下定数を変更：

```python
COLOR_BRAND = colors.HexColor("#1a3a5c")  # 紺
COLOR_GOOD  = colors.HexColor("#2e7d32")  # 緑
COLOR_BAD   = colors.HexColor("#c62828")  # 赤
```

### KPIの追加

1. `loader.py` の `REQUIRED_COLUMNS` に追加
2. `analyzer.py` の `KPI_DIRECTIONS` `KPI_LABELS_JA` `KPI_UNITS` `DEFAULT_WEIGHTS` に追加
3. テストデータも更新

## サンプルデータについて

`sample_data/` の `before.csv` `after.csv` は **合成データ** です。
`generate_sample.py` で再生成可能で、シードを変えれば異なるパターンのデータが得られます。

実データを使う場合は同じカラム形式で `before.csv` `after.csv` を用意してください。

## 今後の展望

- **[choko-tei-analyzer](https://github.com/ugu00x-cell/choko-tei-analyzer) との連携**
  - チョコ停の分類結果（カテゴリ別件数）を自動でCSVに統合し、原因別の改善傾向を可視化
- 月次トレンドへの予測線追加（pandas + 単回帰）
- 業種別ベンチマーク比較（自社 vs 業界平均）の追加
- HTML出力モード（メール添付以外の閲覧用途）

## ライセンス

MIT License
