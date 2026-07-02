# japan-trends-pipeline

[![CI](https://github.com/ShuntaShimizu/japan-trends-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/ShuntaShimizu/japan-trends-pipeline/actions/workflows/ci.yml)
[![Parser health check](https://github.com/ShuntaShimizu/japan-trends-pipeline/actions/workflows/parser-health.yml/badge.svg)](https://github.com/ShuntaShimizu/japan-trends-pipeline/actions/workflows/parser-health.yml)

**X (Twitter) Japan trends → category & affiliate-score analysis → Instagram post generation — built and operated entirely with [Claude Code](https://docs.anthropic.com/en/docs/claude-code).**

A small, production-grade Python pipeline that scrapes the current Japanese X (Twitter) trends, classifies and scores each trend, and generates ready-to-post Instagram captions and hashtags (optionally written by the Claude API, with a template fallback).

It also doubles as a **reference example of a Claude-Code-native project**: the repository ships with `CLAUDE.md`, custom slash commands, `skills/` knowledge files, and PowerShell hooks — the same setup used to build and run it day to day.

---

## Built with Claude Code

This repo is a working example of how a project can be designed, written, and operated end-to-end inside Claude Code. If you are setting up your own Claude-Code-native repo, these are the patterns to copy:

- **`CLAUDE.md` — the project brain.** A short, always-loaded project memory: environment, file map, and `@`-links to the detailed docs in `skills/`. Claude reads this first on every session.
- **Custom slash commands (`.claude/commands/`).** `/fetch` and `/analyze` are one-line command files that run the corresponding script. Type the slash command instead of remembering the exact invocation.
- **`skills/` knowledge files.** Per-script specs (`fetch_trends.md`, `analyze_trends.md`, `generate_post.md`), the environment doc, and the Git workflow conventions. These keep detailed context out of `CLAUDE.md` so it stays lean, and they are surfaced on demand by the hooks below.
- **PreToolUse / PostToolUse hooks (`.claude/settings.json` + `skills/hooks/`).**
  - `pre_bash.ps1` (PreToolUse on `Bash`): inspects the command about to run and injects the matching skill doc as context — e.g. running anything with `git` surfaces `git_workflow.md`, running `fetch_trends` surfaces its spec. Just-in-time documentation.
  - `post_write.ps1` (PostToolUse on `Write`): prints `git status --short` after every file write so changes stay visible.
  - Both hooks resolve the repo root from `$CLAUDE_PROJECT_DIR` (with a `Get-Location` fallback), so the repo is portable — no hardcoded paths.
- **Commits are co-authored with Claude.** Following the convention in `skills/git_workflow.md`: English, verb-first messages, with a `Co-Authored-By: Claude` trailer.

The point: clone this, open it in Claude Code, and you immediately have a real, runnable example of these workflow patterns.

---

## Architecture

```
fetch_trends.py  →  analyze_trends.py  →  generate_post.py
      ↓                    ↓                     ↓
trends_data/*.json   analysis_result.json   data/post_YYYYMMDD.json
                                                  ↓
                                            logs/YYYY-MM-DD.log
```

| File | Role |
|---|---|
| `fetch_trends.py` | Scrapes `trends24.in/japan/` and saves the top trends to `trends_data/` |
| `analyze_trends.py` | Loads the latest fetch, classifies each trend into a category, and computes an affiliate score |
| `generate_post.py` | Turns the top-scored trends into Instagram captions + hashtags (Claude API or template) |
| `run_trends.bat` | Runs fetch → analyze → generate in sequence (Task Scheduler friendly) |
| `CLAUDE.md` | Claude Code project memory |
| `.claude/commands/` | Custom slash commands (`/fetch`, `/analyze`) |
| `skills/` | Knowledge files surfaced to Claude (specs, environment, Git workflow) |
| `skills/hooks/` | PreToolUse / PostToolUse PowerShell hooks |

### Categories & scoring

Each trend is classified by keyword match (`スポーツ` / `エンタメ` / `政治` / `グルメ` / `その他`) and given a base score, then adjusted:

| Category | Base score |
|---|---|
| グルメ (food) | 8 |
| エンタメ (entertainment) | 6 |
| スポーツ (sports) | 5 |
| その他 (other) | 4 |
| 政治 (politics) | 2 |

Boost (+1 each): 新作 / セール / 限定 / 割引 / キャンペーン / 無料 / プレゼント.
Penalty: 最終日 (−1), 終了 (−1), 中止 (−2), 炎上 (−2). Final score is clamped to 0–10.

### Output examples

`analysis_result.json`:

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

`data/post_YYYYMMDD.json`:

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

> The generated content is intentionally Japanese — this is a Japan-focused tool aimed at a Japanese Instagram audience.

---

## Setup

Requires **Python 3.10+** (the code uses `X | None` type syntax).

```bash
pip install -r requirements.txt
pip install -r requirements-optional.txt   # optional: enables Claude API caption generation
```

Configuration is via environment variables (all optional):

| Variable | Default | Purpose |
|---|---|---|
| `POST_ACCOUNT_HANDLE` | `your_account` | Your Instagram handle (no `@`/`#`). Sets the `account` field and brand hashtag. |
| `ANTHROPIC_API_KEY` | _(unset)_ | If set, captions are written by the Claude API. If unset, `generate_post.py` falls back to built-in templates — the pipeline works fully without it. |

```powershell
# PowerShell
$env:POST_ACCOUNT_HANDLE = "your_account"
$env:ANTHROPIC_API_KEY   = "<your-api-key>"   # optional
```

```bash
# bash
export POST_ACCOUNT_HANDLE="your_account"
export ANTHROPIC_API_KEY="<your-api-key>"     # optional
```

---

## Usage

```powershell
# Individual steps
python fetch_trends.py      # fetch the latest Japan trends
python analyze_trends.py    # classify + score
python generate_post.py     # generate captions + hashtags

# All three in sequence (handy for Task Scheduler)
run_trends.bat
```

Fetched data, analysis results, generated posts, and logs are git-ignored — only code and docs are committed.

---

## Testing

```bash
pip install pytest
pytest tests/ -v
```

All tests run offline — no network access or API keys required.

---

## Real-world use

This pipeline powers the Instagram account **[@daily_tekitoryori](https://www.instagram.com/daily_tekitoryori/)**, where it runs daily in production. The OSS version here is genericized (`POST_ACCOUNT_HANDLE`) so you can point it at your own account.

## Responsible scraping

- `trends24.in/japan/` is fetched **once per run**, with a **15-second timeout** and a single request.
- Please be a good citizen: run it on a sane schedule (e.g. hourly at most), and do not run parallel instances hammering the site.
- This project is **not affiliated with X (Twitter) or trends24.in**. Respect their terms of service and `robots.txt`.

## License

[MIT](LICENSE) © 2026 Shunta Shimizu.

---

## 日本語

X（旧Twitter）の日本トレンドを取得 → カテゴリ分類・アフィリエイトスコア算出 → Instagram投稿文を自動生成するパイプラインです。**設計・実装・運用のすべてを [Claude Code](https://docs.anthropic.com/en/docs/claude-code) で行っています。**

### Claude Code ネイティブな構成

このリポジトリは「Claude Code で開発・運用するプロジェクト」の実例にもなっています。

- **`CLAUDE.md`** … プロジェクトメモリ（環境・ファイル構成・各ドキュメントへの `@` リンク）。毎回最初に読み込まれる。
- **カスタムスラッシュコマンド（`.claude/commands/`）** … `/fetch`・`/analyze` でスクリプトを実行。
- **`skills/` ナレッジ** … 各スクリプトの仕様・環境情報・Git ワークフロー規約。
- **PreToolUse / PostToolUse フック（`skills/hooks/`）** … Bash 実行前に関連ドキュメントを自動注入（`pre_bash.ps1`）、ファイル書き込み後に `git status` を表示（`post_write.ps1`）。リポジトリルートは `$CLAUDE_PROJECT_DIR` で解決するためパスのハードコード無し。
- **コミットは Claude との共著**（英語・動詞始まり・`Co-Authored-By: Claude` 付き）。

### セットアップ

Python 3.10 以上。

```bash
pip install -r requirements.txt
pip install -r requirements-optional.txt   # 任意: Claude APIでの投稿文生成を有効化
```

環境変数（いずれも任意）:

- `POST_ACCOUNT_HANDLE` … 投稿先アカウントのハンドル（既定 `your_account`）
- `ANTHROPIC_API_KEY` … 設定すると Claude API で投稿文生成。未設定ならテンプレートにフォールバック。

### 実行

```powershell
python fetch_trends.py      # 取得
python analyze_trends.py    # 分析・スコアリング
python generate_post.py     # 投稿文生成
run_trends.bat              # 3ステップを一括実行
```

### テスト

```bash
pip install pytest
pytest tests/ -v
```

オフラインで実行可能 — ネットワークアクセス・APIキー不要。

### 実運用

Instagram アカウント **[@daily_tekitoryori](https://www.instagram.com/daily_tekitoryori/)** で毎日稼働しています。

### スクレイピングの作法

`trends24.in/japan/` へのアクセスは1回の実行につき1リクエスト（タイムアウト15秒）です。常識的な間隔で実行し、並列で叩かないでください。本プロジェクトは X / trends24.in とは無関係です。

ライセンス: [MIT](LICENSE) © 2026 Shunta Shimizu
