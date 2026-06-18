# fetch_trends.py 仕様

## 定数

```python
URL         = "https://trends24.in/japan/"
TIMEOUT     = int(os.environ.get("TRENDS_TIMEOUT", "15"))  # 秒。環境変数で上書き可
MAX_RETRIES = 2   # 一時的なネットワーク障害時の試行回数
RETRY_WAIT  = 2   # リトライ間隔（秒）
HEADERS     = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
```

タイムアウト/接続失敗時は `RETRY_WAIT` 秒あけて最大 `MAX_RETRIES` 回まで再試行する。

## 処理フロー

1. `requests.get(URL, headers=HEADERS, timeout=TIMEOUT)` で取得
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
| タイムアウト（15秒超過） | stderr に出力 → `None` 返却 |
| `RequestException`（接続失敗等） | stderr に出力 → `None` 返却 |
| `.trend-data-container` 未検出 | stderr に出力 → `None` 返却 |

`None` が返った場合、`__main__` ブロックで `sys.exit(1)` を呼び出す。

## 実行

```powershell
python fetch_trends.py
```

保存先: `trends_data/trends_YYYYMMDD_HHMM.json`
