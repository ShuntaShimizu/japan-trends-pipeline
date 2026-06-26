import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import os
import sys
import time

try:
    from fake_useragent import UserAgent
    _UA = UserAgent()
    def _get_ua() -> str:
        return _UA.random
except Exception:
    def _get_ua() -> str:
        return "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value > 0 else default


TIMEOUT = _env_int("TRENDS_TIMEOUT", 15)
MAX_ATTEMPTS = 2  # 合計試行回数（=1回リトライ）
RETRY_WAIT = 2    # リトライ間隔（秒）
URL = "https://trends24.in/japan/"


def _log(message: str, level: str = "INFO") -> None:
    os.makedirs("logs", exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    timestamp = datetime.now().strftime("%H:%M:%S")
    with open(f"logs/{today}.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}][{level}][fetch] {message}\n")
    print(message, file=sys.stderr if level == "ERROR" else sys.stdout)


def fetch_trends() -> dict | None:
    headers = {"User-Agent": _get_ua()}
    _log(f"UA: {headers['User-Agent'][:60]}...")

    response = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            resp = requests.get(URL, headers=headers, timeout=TIMEOUT)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            _log(f"接続失敗 — {e} [{attempt}/{MAX_ATTEMPTS}]", "ERROR")
        else:
            if resp.status_code >= 500:
                _log(f"サーバエラー {resp.status_code} [{attempt}/{MAX_ATTEMPTS}]", "ERROR")
            elif resp.status_code >= 400:
                _log(f"クライアントエラー {resp.status_code}（リトライしない）", "ERROR")
                return None
            else:
                response = resp
                break
        if attempt < MAX_ATTEMPTS:
            time.sleep(RETRY_WAIT)

    if response is None:
        return None

    try:
        content = response.content.decode("utf-8", errors="replace")
        soup = BeautifulSoup(content, "html.parser")

        container = soup.select_one(".trend-data-container")
        if container is None:
            _log("トレンドデータが見つかりません（ページ構造が変わった可能性があります）", "ERROR")
            return None

        trends = [a.get_text(strip=True) for a in container.select(".trend-link")]
        if not trends:
            _log("トレンドリンクが0件 — セレクタ変更の可能性。ファイルは書き込みません", "ERROR")
            return None
        long_trends = [s.get_text(strip=True) for s in soup.select(".trend-stats-container li")[:5]]

        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        data = {
            "timestamp": timestamp,
            "top_trends": trends[:20],
            "long_running": long_trends,
        }

        os.makedirs("trends_data", exist_ok=True)
        path = f"trends_data/trends_{timestamp}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        _log(f"完了: {len(trends)}件保存 → {path}")
        return data
    except Exception as e:
        _log(f"パース/保存中に予期せぬエラー: {e} — None を返します", "ERROR")
        return None


if __name__ == "__main__":
    result = fetch_trends()
    if result is None:
        sys.exit(1)
