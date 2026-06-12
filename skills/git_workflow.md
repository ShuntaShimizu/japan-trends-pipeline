# Git ワークフロー

## .gitignore ルール

```
trends_data/
*.json
```

- `trends_data/` 以下の取得データは全て除外
- `analysis_result.json` など全 JSON ファイルを除外
- Python スクリプト・Markdown・バッチファイルはコミット対象

## コミット前チェック

```powershell
git status        # 変更ファイルの確認
git diff          # 差分の確認
git add <file>    # ファイルを個別に指定（git add . は使わない）
```

`git add .` や `git add -A` は意図しないファイルを含む可能性があるため使用しない。

## コミットメッセージ規則

- **英語**で記述
- 動詞で始める（add / update / fix / remove / refactor）
- 例:
  - `add analyze_trends.py`
  - `update CLAUDE.md with skills index`
  - `fix encoding error in fetch_trends`
  - `add CLAUDE.md and skills`

## push 手順

```powershell
git push origin main
```

push 完了後は GitHub の URL を確認:
```
https://github.com/ShuntaShimizu/japan-trends-pipeline
```

## よくある操作

```powershell
# 現在の状態確認
git log --oneline -5

# リモートとの差分確認
git fetch origin
git diff HEAD origin/main

# push 後の確認
gh repo view --web   # ブラウザで開く（gh CLI 使用時）
```
