# analyze_trends.py 仕様

## 処理フロー

1. `trends_data/trends_*.json` から最新ファイルを glob で取得
2. 各トレンドワードをカテゴリ分類 → アフィリエイトスコア算出
3. 結果を `analysis_result.json` に保存

## カテゴリ辞書（部分一致）

| カテゴリ | キーワード例 |
|---|---|
| スポーツ | サッカー, 野球, 競馬, テニス, バスケ, リーグ, ワールドカップ … |
| エンタメ | テレビ, ドラマ, 映画, アニメ, アイドル, コンサート, 俳優 … |
| 政治 | 選挙, 国会, 首相, 大臣, 法案, 内閣, 増税 … |
| グルメ | マック, ラーメン, 寿司, カフェ, スイーツ, 新作 … |
| その他 | 上記に該当しないキーワード |

分類は `CATEGORY_KEYWORDS` 辞書との部分一致（先頭カテゴリ優先）。

## アフィリエイトスコア（0〜10点）

ベーススコア（カテゴリ別）:

| カテゴリ | ベース |
|---|---|
| グルメ | 8 |
| エンタメ | 6 |
| スポーツ | 5 |
| その他 | 4 |
| 政治 | 2 |

加算ワード（+1）: 新作, セール, 限定, 割引, キャンペーン, 無料, プレゼント

減算ワード: 最終日 (−1), 終了 (−1), 中止 (−2), 炎上 (−2)

最終スコアは `max(0, min(10, score))` でクランプ。

## 出力: analysis_result.json

```json
{
  "analyzed_at": "2026-05-06 10:00",
  "source_timestamp": "20260506_1000",
  "keywords": [
    {"keyword": "ラーメン", "category": "グルメ", "affiliate_score": 8}
  ],
  "category_summary": {"グルメ": 3, "スポーツ": 5, "その他": 7},
  "top_affiliate": [
    {"keyword": "新作スイーツ", "category": "グルメ", "affiliate_score": 9}
  ]
}
```

`analysis_result.json` は `.gitignore` で除外済み。

## 実行

```powershell
python analyze_trends.py
```
