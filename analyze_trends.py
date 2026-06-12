import json
import os
import sys
from glob import glob
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def _log(message: str, level: str = "INFO") -> None:
    os.makedirs("logs", exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    timestamp = datetime.now().strftime("%H:%M:%S")
    with open(f"logs/{today}.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}][{level}][analyze] {message}\n")
    print(message, file=sys.stderr if level == "ERROR" else sys.stdout)

# カテゴリ分類辞書（部分一致）
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "スポーツ": [
        "サッカー", "野球", "競馬", "テニス", "バスケ", "ラグビー", "ゴルフ",
        "アーセナル", "アトレティコ", "ギョケレシュ", "グリーズマン", "トロサール",
        "シメオネ", "かしわ記念", "リーグ", "ワールドカップ", "オリンピック",
        "マラソン", "プレミア", "チャンピオンズ",
    ],
    "グルメ": [
        "マック", "コロッケ", "抹茶", "チーズケーキ", "サーティワン", "ベーコン",
        "ビーフ", "たまご", "ランチ", "グルメ", "レストラン", "カフェ", "スイーツ",
        "ラーメン", "寿司", "焼肉", "ケーキ", "パン", "コーヒー", "新作",
    ],
    "エンタメ": [
        "ラヴィット", "病院ラジオ", "テレビ", "ドラマ", "映画", "アニメ", "アイドル",
        "ライブ", "コンサート", "ラッピー", "ファンキー柴田", "芸人", "歌手",
        "俳優", "女優", "声優", "ミュージック", "ツアー", "舞台",
    ],
    "政治": [
        "選挙", "国会", "首相", "大臣", "法案", "政府", "政党", "議員",
        "内閣", "与党", "野党", "外交", "予算", "増税", "補助金",
    ],
}

# アフィリエイトスコア基準（カテゴリ別ベーススコア）
CATEGORY_BASE_SCORE: dict[str, int] = {
    "グルメ": 8,
    "エンタメ": 6,
    "スポーツ": 5,
    "政治": 2,
    "その他": 4,
}

# スコア加算ワード
SCORE_BOOST: dict[str, int] = {
    "新作": 1,
    "セール": 1,
    "限定": 1,
    "割引": 1,
    "キャンペーン": 1,
    "無料": 1,
    "プレゼント": 1,
}

# スコア減算ワード
SCORE_PENALTY: dict[str, int] = {
    "最終日": -1,
    "終了": -1,
    "中止": -2,
    "炎上": -2,
}


def classify(keyword: str) -> str:
    for category, words in CATEGORY_KEYWORDS.items():
        if any(w in keyword for w in words):
            return category
    return "その他"


def affiliate_score(keyword: str, category: str) -> int:
    score = CATEGORY_BASE_SCORE[category]
    for word, delta in SCORE_BOOST.items():
        if word in keyword:
            score += delta
    for word, delta in SCORE_PENALTY.items():
        if word in keyword:
            score += delta
    return max(0, min(10, score))


def load_latest_json(data_dir: str = "trends_data") -> dict:
    files = sorted(glob(os.path.join(data_dir, "trends_*.json")))
    if not files:
        raise FileNotFoundError(f"{data_dir}/ に JSON ファイルが見つかりません")
    latest = files[-1]
    _log(f"読み込み: {latest}")
    with open(latest, encoding="utf-8") as f:
        return json.load(f)


def analyze(data: dict) -> dict:
    results = []
    for kw in data.get("top_trends", []):
        cat = classify(kw)
        score = affiliate_score(kw, cat)
        results.append({"keyword": kw, "category": cat, "affiliate_score": score})

    # カテゴリ集計
    category_counts: dict[str, int] = {}
    for r in results:
        category_counts[r["category"]] = category_counts.get(r["category"], 0) + 1

    # スコア上位5件
    top_affiliate = sorted(results, key=lambda x: x["affiliate_score"], reverse=True)[:5]

    return {
        "analyzed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source_timestamp": data.get("timestamp"),
        "keywords": results,
        "category_summary": category_counts,
        "top_affiliate": top_affiliate,
    }


def main() -> None:
    data = load_latest_json()
    result = analyze(data)

    out_path = "analysis_result.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    _log(f"分析完了: {len(result['keywords'])}件 → {out_path}")
    print(f"\n--- 分析結果サマリー ---")
    print(f"キーワード数: {len(result['keywords'])}")
    print(f"カテゴリ内訳: {result['category_summary']}")
    print(f"\nアフィリエイト上位5件:")
    for item in result["top_affiliate"]:
        print(f"  [{item['affiliate_score']:2d}] {item['keyword']} ({item['category']})")
    print(f"\n保存完了 → {out_path}")


if __name__ == "__main__":
    main()
