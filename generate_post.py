"""
generate_post.py
analysis_result.json の top_affiliate / affiliate_candidates 上位3件から
Instagram 投稿文・ハッシュタグを自動生成して data/post_YYYYMMDD.json に保存する。

投稿先アカウントのハンドルは環境変数 POST_ACCOUNT_HANDLE で指定する
（未設定の場合は "your_account"）。

Phase 4: ANTHROPIC_API_KEY が設定されていれば Claude API で自然文生成、
         未設定またはエラー時はテンプレートにフォールバック。
"""

import json
import os
import sys
import random
from datetime import datetime

try:
    import anthropic as _anthropic
    _ANTHROPIC_AVAILABLE = True
except ImportError:
    _ANTHROPIC_AVAILABLE = False

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# 投稿先アカウントのハンドル（@ や # は付けない）
HANDLE = os.environ.get("POST_ACCOUNT_HANDLE", "your_account")
ACCOUNT = f"@{HANDLE}"
BRAND_HASHTAG = f"#{HANDLE}"


def _log(message: str, level: str = "INFO") -> None:
    os.makedirs("logs", exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    timestamp = datetime.now().strftime("%H:%M:%S")
    with open(f"logs/{today}.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}][{level}][generate] {message}\n")
    print(message, file=sys.stderr if level == "ERROR" else sys.stdout)

# ──────────────────────────────────────────
# カテゴリ別：冒頭フック文テンプレート
# ──────────────────────────────────────────
HOOKS: dict[str, list[str]] = {
    "グルメ": [
        "🍴 今SNSで話題沸騰中！",
        "😋 これ知ってた？今トレンドのグルメ",
        "🔥 みんなが注目してる美食ネタ",
        "🍽️ 今日のトレンドはコレ！食べてみたい？",
    ],
    "エンタメ": [
        "📺 今話題になってること、知ってた？",
        "🎬 SNSで盛り上がってるエンタメ情報",
        "🎵 今日のトレンドチェック！",
    ],
    "スポーツ": [
        "⚽ スポーツ好きは必見！今日のトレンド",
        "🏆 今SNSで注目されてるスポーツネタ",
    ],
    "その他": [
        "✨ 今日のトレンドをチェック！",
        "📣 みんなが話してること、見逃さないで",
        "💡 今日気になるワードはコレ",
    ],
}

# ──────────────────────────────────────────
# カテゴリ別：本文テンプレート（{keyword} を埋め込む）
# ──────────────────────────────────────────
BODY_TEMPLATES: dict[str, list[str]] = {
    "グルメ": [
        "「{keyword}」が今日のXトレンド入り🎉\n"
        "気になったらぜひチェックしてみて！\n"
        "毎日の食卓にちょっとのアイデアをプラスしよ🍳\n"
        "\n"
        "▶ 詳細はプロフィールのリンクから👆",

        "「{keyword}」がSNSで大注目📣\n"
        "話題のグルメは早めにチェックが吉✅\n"
        "今日の献立に迷ったらここを参考にしてね🍽️\n"
        "\n"
        "▶ プロフィールリンクをチェックしてね👆",
    ],
    "エンタメ": [
        "「{keyword}」が今ホットな話題🔥\n"
        "気になった人はぜひ調べてみて！\n"
        "毎日のちょっとした発見がたのしい✨\n"
        "\n"
        "▶ 詳細はプロフィールから👆",

        "「{keyword}」でSNSが盛り上がり中📺\n"
        "話題に乗り遅れないようにチェックしよう！\n"
        "\n"
        "▶ プロフィールリンクをチェック👆",
    ],
    "スポーツ": [
        "「{keyword}」がSNSで話題に⚽\n"
        "スポーツ好きは要チェックな情報だよ！\n"
        "\n"
        "▶ 詳細はプロフィールから👆",
    ],
    "その他": [
        "「{keyword}」が今日のXトレンド入り✨\n"
        "気になった人はぜひ調べてみてね！\n"
        "\n"
        "▶ プロフィールリンクをチェックしてね👆",
    ],
}

# ──────────────────────────────────────────
# カテゴリ別：ハッシュタグセット
# ──────────────────────────────────────────
HASHTAG_POOL: dict[str, list[str]] = {
    "グルメ": [
        "#グルメ", "#今日のランチ", "#今日のごはん", "#食べるの大好き",
        "#料理好きな人と繋がりたい", "#日本のグルメ", "#おうちごはん",
        "#簡単レシピ", "#時短料理", "#節約レシピ", "#ご飯記録",
        "#Xトレンド", "#話題のグルメ", "#instafood", "#foodie",
    ],
    "エンタメ": [
        "#エンタメ", "#話題", "#SNS話題", "#おすすめ", "#Xトレンド",
        "#エンタメ好きと繋がりたい", "#日本のSNS", "#知っておきたい",
        "#インスタグラム", "#情報共有",
    ],
    "スポーツ": [
        "#スポーツ", "#スポーツ好きと繋がりたい", "#Xトレンド",
        "#話題のスポーツ", "#応援", "#日本スポーツ", "#スポーツ観戦",
    ],
    "その他": [
        "#Xトレンド", "#話題", "#今日のトレンド", "#SNS", "#日本",
        "#知っておきたい", "#情報収集", "#トレンド情報", "#日常",
        "#おすすめ情報",
    ],
}

# 全カテゴリ共通で付ける固定タグ
COMMON_HASHTAGS: list[str] = [
    BRAND_HASHTAG,
    "#トレンド",
    "#日本トレンド",
]

# ──────────────────────────────────────────
# Claude API システムプロンプト（キャッシュ対象）
# ──────────────────────────────────────────
SYSTEM_PROMPT = f"""\
あなたは日本語Instagramアカウント {ACCOUNT} の投稿文ライターです。

【アカウントのコンセプト】
X（旧Twitter）の日本トレンドを毎日紹介する情報アカウント。
フォロワーは20〜40代の日本人男女。気軽に読めるカジュアルなトーンが特徴。

【投稿文のルール】
1. 冒頭に絵文字を1〜2個使い、フック（引きつける一文）を入れる
2. 本文は3〜5行。「{{keyword}}」がXトレンド入りしたことを自然に伝える
3. 最後に「▶ 詳細はプロフィールのリンクから👆」または類似のCTAを入れる
4. 全体で150〜250文字を目安にする
5. ハッシュタグは本文の後に改行して並べる（本文に含めない）
6. 硬すぎず、SNSらしい自然な日本語で書く

【カテゴリ別トーン】
- グルメ: 食欲をそそる表現、食べたい気持ちを引き出す
- エンタメ: 興味・好奇心を刺激する、見逃し感を与える
- スポーツ: テンションが上がる表現、応援・熱狂感
- その他: 役立つ・知っておきたい情報としてシンプルに紹介

【出力形式】
必ず以下のJSON形式のみで回答してください（他の文字は一切含めない）:
{{{{"caption": "投稿本文（ハッシュタグ除く）", "hashtags": ["#タグ1", "#タグ2", ...]}}}}

hashtags は カテゴリ関連6〜8個 を選んでください。{BRAND_HASHTAG} #トレンド #日本トレンド は含めない（後で自動付与します）。
"""


# ──────────────────────────────────────────
# Claude API による投稿文生成
# ──────────────────────────────────────────
def _generate_with_claude(keyword: str, category: str, score: int) -> dict | None:
    """Claude APIで投稿文生成。失敗時は None を返す。"""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not _ANTHROPIC_AVAILABLE or not api_key:
        return None

    try:
        client = _anthropic.Anthropic(api_key=api_key)
        user_message = (
            f"以下のXトレンドワードに対してInstagram投稿文を生成してください。\n"
            f"キーワード: {keyword}\n"
            f"カテゴリ: {category}\n"
            f"アフィリエイトスコア: {score}/10"
        )

        response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=512,
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},  # システムプロンプトをキャッシュ
                }
            ],
            messages=[{"role": "user", "content": user_message}],
        )

        text = next(
            (block.text for block in response.content if block.type == "text"), ""
        ).strip()

        # JSONとして解析
        parsed = json.loads(text)
        if "caption" not in parsed or "hashtags" not in parsed:
            raise ValueError("caption または hashtags フィールドが見つかりません")

        _log(f"Claude API生成成功: {keyword} (入力:{response.usage.input_tokens}tok / 出力:{response.usage.output_tokens}tok)")
        return parsed

    except json.JSONDecodeError as e:
        _log(f"Claude APIレスポンスのJSONパース失敗: {e} — テンプレートにフォールバック", "ERROR")
        return None
    except Exception as e:
        _log(f"Claude API呼び出し失敗: {e} — テンプレートにフォールバック", "ERROR")
        return None


# ──────────────────────────────────────────
# 投稿文生成
# ──────────────────────────────────────────
def generate_post(item: dict, rank: int) -> dict:
    keyword: str = item["keyword"].lstrip("#")  # 冒頭の # を除去して自然な文に
    category: str = item["category"]
    score: int = item["affiliate_score"]

    # ── Phase 4: Claude APIで生成を試みる ──
    claude_result = _generate_with_claude(keyword, category, score)

    if claude_result:
        # Claude API成功：本文 + APIが選んだタグ + 共通タグ
        body = claude_result["caption"]
        api_tags = claude_result["hashtags"]
        all_tags = api_tags + COMMON_HASHTAGS
        caption = f"{body}\n\n{' '.join(all_tags)}"
        generated_by = "claude_api"
    else:
        # テンプレートフォールバック
        hook = random.choice(HOOKS.get(category, HOOKS["その他"]))
        body_template = random.choice(BODY_TEMPLATES.get(category, BODY_TEMPLATES["その他"]))
        body = body_template.format(keyword=keyword)
        pool = HASHTAG_POOL.get(category, HASHTAG_POOL["その他"])
        selected_tags = random.sample(pool, min(7, len(pool)))
        all_tags = selected_tags + COMMON_HASHTAGS
        caption = f"{hook}\n\n{body}\n\n{' '.join(all_tags)}"
        generated_by = "template"

    return {
        "rank": rank,
        "keyword": item["keyword"],
        "category": category,
        "affiliate_score": score,
        "caption": caption,
        "hashtags": all_tags,
        "character_count": len(caption),
        "generated_by": generated_by,
    }


# ──────────────────────────────────────────
# メイン処理
# ──────────────────────────────────────────
def main() -> None:
    input_path = "analysis_result.json"

    # analysis_result.json を読み込む
    try:
        with open(input_path, encoding="utf-8") as f:
            data: dict = json.load(f)
    except FileNotFoundError:
        _log(f"{input_path} が見つかりません。先に analyze_trends.py を実行してください。", "ERROR")
        sys.exit(1)
    except json.JSONDecodeError as e:
        _log(f"{input_path} のパースに失敗しました: {e}", "ERROR")
        sys.exit(1)

    # top_affiliate / affiliate_candidates 両方に対応
    candidates: list[dict] = data.get("top_affiliate") or data.get("affiliate_candidates") or []
    if not candidates:
        _log("analysis_result.json に top_affiliate / affiliate_candidates が見つかりません。", "ERROR")
        sys.exit(1)

    top3 = candidates[:3]

    # 投稿文生成
    posts = [generate_post(item, rank=i + 1) for i, item in enumerate(top3)]

    # 出力 JSON 組み立て（日付ファイル名）
    now = datetime.now()
    output = {
        "generated_at": now.strftime("%Y-%m-%d %H:%M"),
        "source_analyzed_at": data.get("analyzed_at"),
        "account": ACCOUNT,
        "posts": posts,
    }

    os.makedirs("data", exist_ok=True)
    out_path = f"data/post_{now.strftime('%Y%m%d')}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # サマリー表示 & ログ
    _log(f"生成完了: {len(posts)}件 → {out_path}")
    print(f"\n--- 投稿文生成完了 ---")
    print(f"生成日時    : {output['generated_at']}")
    print(f"対象アカウント: {output['account']}")
    print(f"投稿数      : {len(posts)}")
    print()
    for post in posts:
        mode = "🤖 Claude API" if post.get("generated_by") == "claude_api" else "📝 テンプレート"
        print(f"【#{post['rank']}】{post['keyword']} (スコア:{post['affiliate_score']}) "
              f"/ {post['character_count']}文字 [{mode}]")
        print("-" * 60)
        print(post["caption"])
        print()

    print(f"保存完了 → {out_path}")


if __name__ == "__main__":
    main()
