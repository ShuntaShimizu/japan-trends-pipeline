# fetch_trends.py 仕様

## 定数

```python
URL          = "https://trends24.in/japan/"
TIMEOUT      = _env_int("TRENDS_TIMEOUT", 15)  # 秒。環境変数で上書き可（無効値は無視）
MAX_ATTEMPTS = 2   # 合計試行回数（=1回リトライ）
RETRY_WAIT   = 2   # リトライ間隔（秒）
```

`TRENDS_TIMEOUT` が非数値・0以下・空文字の場合はデフォルト値（15）にフォールバックし、
インポート時クラッシュを防ぐ（`_env_int` ヘルパーを使用）。

タイムアウト・接続エラー・HTTP 5xx 時は `RETRY_WAIT` 秒あけて最大 `MAX_ATTEMPTS` 回まで再試行する。
HTTP 4xx 時はリトライせず即座に `None` を返す。

## 処理フロー

1. `requests.get(URL, headers=headers, timeout=TIMEOUT)` で取得
2. `response.content.decode("utf-8", errors="replace")` で UTF-8 デコード
3. BeautifulSoup でパース
4. `.trend-data-container` 内の `.trend-link` からトレンドワード抽出（上位20件）
5. `.trend-stats-container li` から長期トレンド抽出（上位5件）
6. `trends_data/trends_YYYYMMDD_HHMM.json` に保存

## 出力形式

```json
{
  "timestamp": "20260506_1000",
  "top_trends": ["キーワード1", "キーワード2", ...],
  "long_running": ["キーワードA", "キーワードB", ...]
}
```

## エラー処理

| 状況 | 処理 |
|---|---|
| タイムアウト（`Timeout`）| エラーログ → リトライ（最大 `MAX_ATTEMPTS` 回） |
| 接続エラー（`ConnectionError`）| エラーログ → リトライ（最大 `MAX_ATTEMPTS` 回） |
| HTTP 5xx（サーバエラー）| エラーログ → リトライ（最大 `MAX_ATTEMPTS` 回） |
| HTTP 4xx（クライアントエラー）| エラーログ → 即リトライなし → `None` 返却 |
| `.trend-link` が0件（セレクタ変更）| エラーログ → ファイル書き込みせず `None` 返却 |
| パース/保存中の予期せぬ例外 | エラーログ → `None` 返却（クラッシュしない） |
| 全試行失敗 | `None` 返却 |
| `.trend-data-container` 未検出 | stderr に出力 → `None` 返却 |

`None` が返った場合、`__main__` ブロックで `sys.exit(1)` を呼び出す。

## 実行

```powershell
python fetch_trends.py
```

保存先: `trends_data/trends_YYYYMMDD_HHMM.json`
