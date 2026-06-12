# generate_post.py 仕様

## 役割

`analysis_result.json` の `top_affiliate`（上位3件）から
Instagram 投稿文とハッシュタグを自動生成し `data/post_YYYYMMDD.json` に保存する。

投稿先アカウントのハンドルは環境変数で指定する。

## 環境変数

| 変数 | 既定値 | 用途 |
|---|---|---|
| `POST_ACCOUNT_HANDLE` | `your_account` | 投稿先アカウントのハンドル（`@` / `#` は付けない） |
| `ANTHROPIC_API_KEY` | （未設定） | 設定時は Claude API で自然文生成。未設定時はテンプレートにフォールバック |

`POST_ACCOUNT_HANDLE=foo` のとき、出力の `account` は `@foo`、
ブランドハッシュタグは `#foo` になる。

## 処理フロー

1. `analysis_result.json` を読み込む
2. `top_affiliate` または `affiliate_candidates` から上位3件を取得
3. カテゴリ別テンプレート（または Claude API）で本文・フック・ハッシュタグを生成
4. `data/post_YYYYMMDD.json` に保存

## テンプレート構造

```
{hook}          ← カテゴリ別ランダム選択
{body}          ← keyword を埋め込んだ本文テンプレート
{hashtags}      ← カテゴリ固有7個 + 共通3個 (#${POST_ACCOUNT_HANDLE} 等)
```

## 出力: data/post_YYYYMMDD.json

```json
{
  "generated_at": "2026-05-11 10:00",
  "source_analyzed_at": "2026-05-11 10:00",
  "account": "@your_account",
  "posts": [
    {
      "rank": 1,
      "keyword": "#サーティワン新作",
      "category": "グルメ",
      "affiliate_score": 9,
      "caption": "🍽️ 今日のトレンドは...",
      "hashtags": ["#グルメ", "...", "#your_account"],
      "character_count": 190,
      "generated_by": "template"
    }
  ]
}
```

`data/` 以下は `.gitignore` 対象。

## 実行

```powershell
python generate_post.py
```

`run_trends.bat` から自動実行（fetch → analyze → generate の順）。

## エラーケース

| 状況 | 処理 |
|---|---|
| `analysis_result.json` が存在しない | stderr に出力 → `sys.exit(1)` |
| JSON パースエラー | stderr に出力 → `sys.exit(1)` |
| `top_affiliate` / `affiliate_candidates` が空 | stderr に出力 → `sys.exit(1)` |
