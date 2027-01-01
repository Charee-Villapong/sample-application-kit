"""entry_check のテスト。"""

import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import entry_check as ec  # noqa: E402

GOOD = {
    "campaign_url": "https://example.com/campaign",
    "opened_at": "2026-12-24T10:00:00+09:00",
    "shares_with_third_party": False,
    "phone_contact": False,
    "joint_campaign_shares": False,
    "exclusions_checked": {"会員登録が要る": False},
}


def test_clean_candidate_passes():
    assert ec.gate(GOOD) == {"apply": True, "reasons": []}


@pytest.mark.parametrize(
    "change",
    [
        {"campaign_url": ""},
        {"opened_at": None},
        {"shares_with_third_party": True},
        {"phone_contact": None},
        {"joint_campaign_shares": "no"},
        {"exclusions_checked": {}},
        {"exclusions_checked": {"会員登録が要る": True}},
        {"exclusions_checked": {"会員登録が要る": None}},
    ],
)
def test_risky_or_unread_terms_stop(change):
    result = ec.gate({**GOOD, **change})
    assert result["apply"] is False
    assert len(result["reasons"]) == 1


def row(number, kind="draw", **changes):
    return {"id": number, "kind": kind, "applied": True, **changes}


def test_count_keeps_categories_apart():
    rows = [
        row("a"),
        row("a"),
        row("b", entries=3),
        row("c", "sample"),
        row("d", "undecided"),
        row("e", applied=False),
        row("f", trashed=True),
    ]
    assert ec.count(rows) == {
        "抽選": 4,
        "サンプル": 1,
        "未分類": 1,
        "合計": 6,
        "数えなかった行": {"重複": 1, "未応募": 1, "ごみ箱": 1},
    }


def entry(winners, **changes):
    base = {"kind": "draw", "phase": "open", "winners_verified": True}
    return {**base, "winners": winners, **changes}


def test_expectation_uses_only_verified_draws():
    entries = [
        entry(100),
        entry(5000, phase="pending"),
        entry(None),
        entry(10, winners_verified=False),
        entry(10, kind="sample"),
    ]
    result = ec.expect({"applicants": [1000, 10000], "entries": entries})
    assert result["計算に入れた件数"] == 2
    assert sum(result["入れなかった件数"].values()) == 3
    assert result["締切と発表の状況"] == {"open": 1, "pending": 1, "finished": 0}
    small, large = result["見込み"]
    assert small["当選の見込み"] == 1.1  # 1件の見込みは1を超えない
    assert small["一番大きい1件を除いた見込み"] == 0.1
    assert large["当選の見込み"] == 0.51


def run(monkeypatch, command, data):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(data)))
    return ec.main([command])


def test_exit_codes(monkeypatch, capsys):
    assert run(monkeypatch, "gate", GOOD) == 0
    assert run(monkeypatch, "gate", {}) == 1
    assert run(monkeypatch, "count", [row("a")]) == 0
    assert run(monkeypatch, "count", [row("a", "lottery")]) == 2
    assert run(monkeypatch, "count", [row("a", applied=None)]) == 2
    assert run(monkeypatch, "count", {}) == 2
    assert run(monkeypatch, "expect", {"applicants": [1000], "entries": []}) == 2
    capsys.readouterr()
