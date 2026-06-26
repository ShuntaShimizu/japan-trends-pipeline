"""
Offline tests for analyze_trends.py and generate_post.py.

All subprocesses run with cwd set to a temporary directory that contains
the required input files, mirroring how the scripts are normally invoked
from the repo root.  Network access is never performed.
"""

import json
import os
import shutil
import subprocess
import sys
from glob import glob
from pathlib import Path

import pytest

# Ensure fetch_trends is importable from repo root
if str(Path(__file__).parent.parent.resolve()) not in sys.path:
    sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).parent.parent.resolve()
ANALYZE_SCRIPT = REPO_ROOT / "analyze_trends.py"
GENERATE_SCRIPT = REPO_ROOT / "generate_post.py"
FIXTURE = Path(__file__).parent / "fixtures" / "trends_sample.json"


def _run(script: Path, tmpdir: Path, extra_env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a pipeline script inside *tmpdir* and return the result."""
    env = os.environ.copy()
    # Guarantee UTF-8 output on Windows (avoids cp932 decode errors)
    env["PYTHONIOENCODING"] = "utf-8"
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(script)],
        cwd=str(tmpdir),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


# ===========================================================================
# Helpers / fixtures
# ===========================================================================


@pytest.fixture()
def tmp_with_trends(tmp_path):
    """A temporary directory pre-populated with trends_data/trends_sample.json."""
    trends_dir = tmp_path / "trends_data"
    trends_dir.mkdir()
    shutil.copy(FIXTURE, trends_dir / "trends_20260601_1000.json")
    return tmp_path


@pytest.fixture()
def tmp_with_analysis(tmp_path):
    """A temporary directory pre-populated with a minimal analysis_result.json."""
    analysis = {
        "analyzed_at": "2026-06-01 10:00",
        "source_timestamp": "20260601_1000",
        "keywords": [
            {"keyword": "ラーメン", "category": "グルメ", "affiliate_score": 8},
            {"keyword": "サッカー日本代表", "category": "スポーツ", "affiliate_score": 5},
            {"keyword": "新作スイーツ", "category": "グルメ", "affiliate_score": 9},
        ],
        "category_summary": {"グルメ": 2, "スポーツ": 1},
        "top_affiliate": [
            {"keyword": "新作スイーツ", "category": "グルメ", "affiliate_score": 9},
            {"keyword": "ラーメン", "category": "グルメ", "affiliate_score": 8},
            {"keyword": "サッカー日本代表", "category": "スポーツ", "affiliate_score": 5},
        ],
    }
    out = tmp_path / "analysis_result.json"
    out.write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    return tmp_path


# ===========================================================================
# analyze_trends.py tests
# ===========================================================================


class TestAnalyzeTrends:
    def test_analysis_result_created(self, tmp_with_trends):
        """analyze_trends.py writes analysis_result.json in cwd."""
        result = _run(ANALYZE_SCRIPT, tmp_with_trends)
        assert result.returncode == 0, f"analyze_trends.py failed:\n{result.stderr}"
        assert (tmp_with_trends / "analysis_result.json").exists()

    def test_output_has_required_keys(self, tmp_with_trends):
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        for key in ("analyzed_at", "source_timestamp", "keywords", "category_summary", "top_affiliate"):
            assert key in data, f"Missing key: {key}"

    def test_scores_within_range(self, tmp_with_trends):
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        for kw in data["keywords"]:
            score = kw["affiliate_score"]
            assert 0 <= score <= 10, f"Score out of range for {kw['keyword']}: {score}"

    def test_ramen_is_gourmet(self, tmp_with_trends):
        """ラーメン must be classified as グルメ."""
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        ramen = next((k for k in data["keywords"] if k["keyword"] == "ラーメン"), None)
        assert ramen is not None, "ラーメン not found in keywords"
        assert ramen["category"] == "グルメ", f"Expected グルメ, got {ramen['category']}"

    def test_election_is_politics(self, tmp_with_trends):
        """選挙速報 must be classified as 政治."""
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        senkyo = next((k for k in data["keywords"] if k["keyword"] == "選挙速報"), None)
        assert senkyo is not None, "選挙速報 not found in keywords"
        assert senkyo["category"] == "政治", f"Expected 政治, got {senkyo['category']}"

    def test_soccer_is_sports(self, tmp_with_trends):
        """サッカー日本代表 must be classified as スポーツ."""
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        soccer = next((k for k in data["keywords"] if k["keyword"] == "サッカー日本代表"), None)
        assert soccer is not None, "サッカー日本代表 not found in keywords"
        assert soccer["category"] == "スポーツ", f"Expected スポーツ, got {soccer['category']}"

    def test_boost_word_increases_score(self, tmp_with_trends):
        """新作スイーツ (グルメ base=8, boost 新作+1) must score >= 9."""
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        item = next((k for k in data["keywords"] if k["keyword"] == "新作スイーツ"), None)
        assert item is not None, "新作スイーツ not found"
        assert item["affiliate_score"] >= 9, f"Expected >=9, got {item['affiliate_score']}"

    def test_source_timestamp_preserved(self, tmp_with_trends):
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        assert data["source_timestamp"] == "20260601_1000"

    def test_top_affiliate_is_list(self, tmp_with_trends):
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        assert isinstance(data["top_affiliate"], list)
        assert len(data["top_affiliate"]) > 0

    def test_keyword_count_matches_fixture(self, tmp_with_trends):
        """Fixture has 20 top_trends — all 20 must appear in keywords."""
        _run(ANALYZE_SCRIPT, tmp_with_trends)
        data = json.loads((tmp_with_trends / "analysis_result.json").read_text(encoding="utf-8"))
        assert len(data["keywords"]) == 20


# ===========================================================================
# generate_post.py tests
# ===========================================================================


class TestGeneratePost:
    def _run_generate(self, tmpdir: Path, handle: str = "testacct") -> subprocess.CompletedProcess:
        return _run(
            GENERATE_SCRIPT,
            tmpdir,
            extra_env={
                "POST_ACCOUNT_HANDLE": handle,
                # Force template fallback — explicitly remove the key
                "ANTHROPIC_API_KEY": "",
            },
        )

    def test_post_file_created(self, tmp_with_analysis):
        result = self._run_generate(tmp_with_analysis)
        assert result.returncode == 0, f"generate_post.py failed:\n{result.stderr}"
        posts = list((tmp_with_analysis / "data").glob("post_*.json"))
        assert len(posts) == 1, f"Expected 1 post file, found {len(posts)}"

    def test_account_field(self, tmp_with_analysis):
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        assert data["account"] == "@testacct", f"Expected @testacct, got {data['account']}"

    def test_brand_hashtag_in_tags(self, tmp_with_analysis):
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        for post in data["posts"]:
            assert "#testacct" in post["hashtags"], (
                f"#testacct not found in hashtags for rank {post['rank']}: {post['hashtags']}"
            )

    def test_posts_count(self, tmp_with_analysis):
        """Should produce 1–3 posts (fixture has exactly 3 top_affiliate items)."""
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        assert 1 <= len(data["posts"]) <= 3

    def test_caption_nonempty(self, tmp_with_analysis):
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        for post in data["posts"]:
            assert post["caption"].strip(), f"Empty caption for rank {post['rank']}"

    def test_generated_by_template(self, tmp_with_analysis):
        """Without ANTHROPIC_API_KEY, generated_by must be 'template'."""
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        for post in data["posts"]:
            assert post["generated_by"] == "template", (
                f"Expected template, got {post['generated_by']} for rank {post['rank']}"
            )

    def test_required_post_keys(self, tmp_with_analysis):
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        required_keys = {"rank", "keyword", "category", "affiliate_score", "caption", "hashtags", "character_count", "generated_by"}
        for post in data["posts"]:
            missing = required_keys - set(post.keys())
            assert not missing, f"Missing keys in post rank {post['rank']}: {missing}"

    def test_missing_analysis_exits_nonzero(self, tmp_path):
        """generate_post.py must exit non-zero when analysis_result.json is absent."""
        result = self._run_generate(tmp_path)
        assert result.returncode != 0

    def test_output_has_top_level_keys(self, tmp_with_analysis):
        self._run_generate(tmp_with_analysis)
        post_file = next((tmp_with_analysis / "data").glob("post_*.json"))
        data = json.loads(post_file.read_text(encoding="utf-8"))
        for key in ("generated_at", "source_analyzed_at", "account", "posts"):
            assert key in data, f"Missing top-level key: {key}"


# ===========================================================================
# fetch_trends.py resilience tests  (offline, no network, no real sleeps)
# ===========================================================================

import requests as _requests  # noqa: E402 — used only for fake classes below
import fetch_trends as _ft    # noqa: E402
import generate_post as _gp  # noqa: E402


class _FakeResponse:
    """Minimal stand-in for requests.Response (Fix 2 checks status_code directly)."""
    def __init__(self, status_code: int, content: bytes = b""):
        self.status_code = status_code
        self.content = content

    def raise_for_status(self):  # pragma: no cover — not called by new code
        pass


_MINIMAL_HTML = (
    b'<html><body>'
    b'<div class="trend-data-container">'
    b'<a class="trend-link">X</a>'
    b'</div></body></html>'
)


class TestFetchResilience:
    # -----------------------------------------------------------------------
    # Fix 1: _env_int
    # -----------------------------------------------------------------------
    def test_env_int_none_returns_default(self, monkeypatch):
        monkeypatch.delenv("TRENDS_TIMEOUT", raising=False)
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 15

    def test_env_int_empty_string_returns_default(self, monkeypatch):
        monkeypatch.setenv("TRENDS_TIMEOUT", "")
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 15

    def test_env_int_non_numeric_returns_default(self, monkeypatch):
        monkeypatch.setenv("TRENDS_TIMEOUT", "abc")
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 15

    def test_env_int_bad_suffix_returns_default(self, monkeypatch):
        monkeypatch.setenv("TRENDS_TIMEOUT", "20s")
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 15

    def test_env_int_zero_returns_default(self, monkeypatch):
        monkeypatch.setenv("TRENDS_TIMEOUT", "0")
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 15

    def test_env_int_negative_returns_default(self, monkeypatch):
        monkeypatch.setenv("TRENDS_TIMEOUT", "-5")
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 15

    def test_env_int_valid_returns_parsed(self, monkeypatch):
        monkeypatch.setenv("TRENDS_TIMEOUT", "30")
        assert _ft._env_int("TRENDS_TIMEOUT", 15) == 30

    # -----------------------------------------------------------------------
    # Fix 2: 4xx → return None, no retry
    # -----------------------------------------------------------------------
    def test_4xx_returns_none_no_retry(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(_ft, "time", type(sys)("time"))
        _ft.time.sleep = lambda _: None  # type: ignore[attr-defined]

        call_count = 0

        def fake_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return _FakeResponse(404)

        monkeypatch.setattr(_ft.requests, "get", fake_get)
        result = _ft.fetch_trends()
        assert result is None
        assert call_count == 1, f"Expected 1 call (no retry on 4xx), got {call_count}"

    # -----------------------------------------------------------------------
    # Fix 2 + retry: first Timeout, then 200 with parseable HTML → success
    # -----------------------------------------------------------------------
    def test_retry_on_timeout_then_success(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)

        sleep_calls = []
        monkeypatch.setattr(_ft.time, "sleep", lambda s: sleep_calls.append(s))

        call_count = 0

        def fake_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise _requests.exceptions.Timeout("timed out")
            return _FakeResponse(200, _MINIMAL_HTML)

        monkeypatch.setattr(_ft.requests, "get", fake_get)
        result = _ft.fetch_trends()
        assert result is not None, "Expected successful dict on second attempt"
        assert isinstance(result, dict)
        assert call_count == 2
        # One sleep between attempts
        assert len(sleep_calls) == 1

    # -----------------------------------------------------------------------
    # All attempts raise Timeout → None, called MAX_ATTEMPTS times
    # -----------------------------------------------------------------------
    def test_all_timeout_returns_none(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(_ft.time, "sleep", lambda _: None)

        call_count = 0

        def fake_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            raise _requests.exceptions.Timeout("timed out")

        monkeypatch.setattr(_ft.requests, "get", fake_get)
        result = _ft.fetch_trends()
        assert result is None
        assert call_count == _ft.MAX_ATTEMPTS

    # -----------------------------------------------------------------------
    # 5xx on all attempts → None, called MAX_ATTEMPTS times
    # -----------------------------------------------------------------------
    def test_5xx_all_attempts_returns_none(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(_ft.time, "sleep", lambda _: None)

        call_count = 0

        def fake_get(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return _FakeResponse(500)

        monkeypatch.setattr(_ft.requests, "get", fake_get)
        result = _ft.fetch_trends()
        assert result is None
        assert call_count == _ft.MAX_ATTEMPTS

    # -----------------------------------------------------------------------
    # Fix A: container present but zero trend-link → None, no file written
    # -----------------------------------------------------------------------
    def test_empty_trends_returns_none_no_file(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(_ft.time, "sleep", lambda _: None)
        html = b'<html><body><div class="trend-data-container"></div></body></html>'
        monkeypatch.setattr(_ft.requests, "get", lambda *a, **k: _FakeResponse(200, html))
        result = _ft.fetch_trends()
        assert result is None
        files = list((tmp_path / "trends_data").glob("*.json")) if (tmp_path / "trends_data").exists() else []
        assert files == [], "No JSON file should be written on empty result"

    # -----------------------------------------------------------------------
    # Fix A/success: >20 trend-links → exactly 20 saved, correct keys
    # -----------------------------------------------------------------------
    def test_success_caps_at_20_and_writes_file(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(_ft.time, "sleep", lambda _: None)
        links = b"".join(b'<a class="trend-link">kw</a>' for _ in range(25))
        html = b'<html><body><div class="trend-data-container">' + links + b'</div></body></html>'
        monkeypatch.setattr(_ft.requests, "get", lambda *a, **k: _FakeResponse(200, html))
        result = _ft.fetch_trends()
        assert result is not None
        assert len(result["top_trends"]) == 20
        assert set(result.keys()) == {"timestamp", "top_trends", "long_running"}
        files = list((tmp_path / "trends_data").glob("trends_*.json"))
        assert len(files) == 1
        saved = json.loads(files[0].read_text(encoding="utf-8"))
        assert len(saved["top_trends"]) == 20

    # -----------------------------------------------------------------------
    # Fix B: parse-level exception → None (no crash)
    # -----------------------------------------------------------------------
    def test_parse_exception_returns_none(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(_ft.time, "sleep", lambda _: None)
        monkeypatch.setattr(_ft.requests, "get", lambda *a, **k: _FakeResponse(200, _MINIMAL_HTML))
        def boom(*a, **k):
            raise RuntimeError("parse blew up")
        monkeypatch.setattr(_ft, "BeautifulSoup", boom)
        result = _ft.fetch_trends()
        assert result is None


# ===========================================================================
# generate_post.py — Claude API path (Fix C: was entirely uncovered)
# ===========================================================================


class _FakeBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text


class _FakeUsage:
    input_tokens = 10
    output_tokens = 20


class _FakeMessage:
    def __init__(self, text):
        self.content = [_FakeBlock(text)]
        self.usage = _FakeUsage()


def _make_fake_anthropic(reply_text):
    class _FakeMessages:
        def create(self, **kwargs):
            return _FakeMessage(reply_text)

    class _FakeAnthropic:
        def __init__(self, *args, **kwargs):
            self.messages = _FakeMessages()

    return _FakeAnthropic


@pytest.mark.skipif(not _gp._ANTHROPIC_AVAILABLE, reason="anthropic package not installed")
class TestGenerateWithClaude:
    ITEM = {"keyword": "ラーメン", "category": "グルメ", "affiliate_score": 8}

    def _setup(self, monkeypatch, tmp_path, reply_text):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        monkeypatch.setattr(_gp, "_ANTHROPIC_AVAILABLE", True)
        monkeypatch.setattr(_gp._anthropic, "Anthropic", _make_fake_anthropic(reply_text))

    def test_valid_json_marks_claude_api(self, monkeypatch, tmp_path):
        self._setup(monkeypatch, tmp_path, '{"caption": "テスト本文です", "hashtags": ["#a", "#b"]}')
        post = _gp.generate_post(dict(self.ITEM), rank=1)
        assert post["generated_by"] == "claude_api"
        assert "#a" in post["hashtags"]

    def test_bad_json_falls_back_to_template(self, monkeypatch, tmp_path):
        self._setup(monkeypatch, tmp_path, "これはJSONではありません")
        post = _gp.generate_post(dict(self.ITEM), rank=1)
        assert post["generated_by"] == "template"

    def test_missing_field_falls_back_to_template(self, monkeypatch, tmp_path):
        self._setup(monkeypatch, tmp_path, '{"caption": "本文だけでhashtagsが無い"}')
        post = _gp.generate_post(dict(self.ITEM), rank=1)
        assert post["generated_by"] == "template"

    def test_no_api_key_returns_none_directly(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        monkeypatch.setattr(_gp, "_ANTHROPIC_AVAILABLE", True)
        assert _gp._generate_with_claude("ラーメン", "グルメ", 8) is None
