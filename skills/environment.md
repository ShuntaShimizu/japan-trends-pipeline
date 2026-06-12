# 環境情報

## OS / シェル

- OS: Windows 11 Home
- シェル: PowerShell（デフォルト）

## 作業ディレクトリ

リポジトリルートで実行する（スクリプトは相対パスで動作する）。
Claude Code のフックは `$CLAUDE_PROJECT_DIR` でリポジトリルートを解決する。

## Python 実行

- コマンド: `python`
- 文字化け防止のため各スクリプト冒頭に必須:
  ```python
  sys.stdout.reconfigure(encoding="utf-8")
  sys.stderr.reconfigure(encoding="utf-8")
  ```

## MCP サーバー

| サーバー | 用途 | 状態 |
|---|---|---|
| github | リポジトリ操作・PR・Issue | Connected |
| playwright | ブラウザ自動操作・スクレイピング補助 | Connected |
| context7 | ライブラリ最新ドキュメント取得 | Connected |

## Git リポジトリ

- Remote: https://github.com/ShuntaShimizu/japan-trends-pipeline
- ブランチ戦略: main に直接 push（小規模プロジェクト）
