# japan-trends-pipeline — Japan Trends Analyzer

Japan Twitter トレンドを取得・分析してアフィリエイト候補を抽出するCLIツール。

## 環境

- OS: Windows 11 / PowerShell
- 作業ディレクトリ: リポジトリルート（相対パスで実行）
- Python: `python`（各スクリプト冒頭で `sys.stdout.reconfigure(encoding="utf-8")` 必須）
- MCP: github / playwright / context7（全て Connected）
- Git remote: https://github.com/ShuntaShimizu/japan-trends-pipeline

## ファイル一覧

| ファイル | 役割 |
|---|---|
| `fetch_trends.py` | trends24.in/japan/ からトレンドを取得して `trends_data/` に保存 |
| `analyze_trends.py` | 最新 JSON を読み込み、カテゴリ分類・アフィリエイトスコアを算出 |
| `generate_post.py` | analysis_result.json からInstagram投稿文を生成 |
| `run_trends.bat` | fetch → analyze → generate を連続実行するバッチファイル |
| `trends_data/` | 取得データ保存先（.gitignore 除外） |
| `analysis_result.json` | 分析結果（.gitignore 除外） |

## 詳細ドキュメント

- 環境・実行方法: @skills/environment.md
- fetch_trends.py 仕様: @skills/fetch_trends.md
- analyze_trends.py 仕様: @skills/analyze_trends.md
- Git ワークフロー: @skills/git_workflow.md
- generate_post.py 仕様: @skills/generate_post.md
