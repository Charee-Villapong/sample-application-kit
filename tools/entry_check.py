#!/usr/bin/env python3
"""懸賞の応募可否、件数、当選の見込みを、決まったやり方で計算する。

規約のページを読むのは人かエージェント。読んだ結果を JSON にして標準入力で
渡すと、応募してよいかの判定と集計をコードが行う。

使い方:
    entry_check.py gate   < candidate.json
    entry_check.py count  < rows.json
    entry_check.py expect < model.json

終了コード: 0 = 進んでよい、1 = 応募を止める（gate だけ）、2 = 入力の誤り。
"""

import argparse
import json
import sys
from collections import Counter

# 規約を読んで、必ず true か false で答える項目
STOP_CLAUSES = {
    "shares_with_third_party": "入力した情報を、スポンサーや第三者へ渡す",
    "phone_contact": "電話での案内や連絡がある",
    "joint_campaign_shares": "共同企画で、他社へ情報が渡る",
}
KINDS = {"draw": "抽選", "sample": "サンプル", "undecided": "未分類"}
PHASES = ("open", "pending", "finished")


class InputError(ValueError):
    """入力の書き方が違う。"""


def need(row, key, kind):
    """必須の項目を、型を確かめて取り出す。"""
    value = row.get(key)
    if type(value) is not kind or value == "":
        raise InputError(f"{key} は {kind.__name__} で書いてください: {value!r}")
    return value


def exclusion_reasons(checked):
    """本人が決めた除外条件との照合の、足りないところを返す。"""
    if not isinstance(checked, dict) or not checked:
        return ["本人が決めた除外条件との照合がない"]
    return [
        f"除外条件に当たるか、確かめられていない: {name}"
        for name, hit in checked.items()
        if hit is not False
    ]


def gate(candidate):
    """応募してよいかを返す。読めていない項目が1つでもあれば止める。"""
    reasons = []
    url = str(candidate.get("campaign_url") or "")
    if not url.startswith("https://"):
        reasons.append("応募ページの URL がない")
    if not candidate.get("opened_at"):
        reasons.append("応募ページを開いた日時がない")
    for key, meaning in STOP_CLAUSES.items():
        value = candidate.get(key)
        if value is True:
            reasons.append(meaning)
        elif value is not False:
            reasons.append(f"規約で確かめられていない: {meaning}")
    reasons += exclusion_reasons(candidate.get("exclusions_checked"))
    return {"apply": not reasons, "reasons": reasons}


def count(rows):
    """応募済みの件数を種類ごとに数える。数えなかった行も理由つきで返す。"""
    totals, excluded, seen = Counter(), Counter(), set()
    for row in rows:
        number, kind = need(row, "id", str), need(row, "kind", str)
        if kind not in KINDS:
            raise InputError(f"kind は {'、'.join(KINDS)} のどれかです: {kind}")
        entries = row.get("entries", 1)
        if type(entries) is not int or entries < 1:
            raise InputError(f"entries は1以上の整数です: {entries!r}")
        if row.get("trashed"):
            excluded["ごみ箱"] += 1
        elif not need(row, "applied", bool):
            excluded["未応募"] += 1
        elif number in seen:
            excluded["重複"] += 1
        else:
            seen.add(number)
            totals[kind] += entries
    result = {label: totals[kind] for kind, label in KINDS.items()}
    return {**result, "合計": sum(totals.values()), "数えなかった行": dict(excluded)}


def chance(row, applicants):
    """1件の当選の見込み。1を超えない。"""
    return min(1.0, row["winners"] * row.get("entries", 1) / applicants)


def left_out_reason(row):
    """見込みの計算に入れない理由を返す。入れるなら None。"""
    kind, phase = need(row, "kind", str), need(row, "phase", str)
    if kind not in KINDS or phase not in PHASES:
        raise InputError(f"kind か phase の値が違います: {kind}、{phase}")
    winners = row.get("winners")
    if kind != "draw":
        return "抽選ではない"
    if winners is None:
        return "当選者数の公表がない"
    if type(winners) is not int or winners < 0:
        raise InputError(f"winners は0以上の整数です: {winners!r}")
    if row.get("winners_verified") is not True:
        return "当選者数の内訳を確かめていない"
    return None


def outlook(used, applicants):
    """応募者数の仮定1つ分の見込みを返す。"""
    chances = [chance(row, applicants) for row in used]
    total, top = sum(chances), max(chances, default=0.0)
    return {
        "応募者数の仮定": applicants,
        "当選の見込み": round(total, 3),
        "一番大きい1件を除いた見込み": round(total - top, 3),
    }


def expect(model):
    """抽選だけを対象に、応募者数の仮定ごとの当選見込みを返す。

    winners には、本人が応募した賞の当選者数だけを入れる。
    """
    scenarios = model.get("applicants") or []
    if len(scenarios) < 2 or any(type(a) is not int or a < 1 for a in scenarios):
        raise InputError("applicants は、1以上の整数を2つ以上書いてください")
    used, left_out, phases = [], Counter(), Counter()
    for row in need(model, "entries", list):
        reason = left_out_reason(row)
        if reason:
            left_out[reason] += 1
        else:
            used.append(row)
            phases[row["phase"]] += 1
    return {
        "計算に入れた件数": len(used),
        "締切と発表の状況": {phase: phases[phase] for phase in PHASES},
        "入れなかった件数": dict(left_out),
        "見込み": [outlook(used, applicants) for applicants in scenarios],
        "注意": "応募者数は仮定。大きい企画ほど応募者も多く、見込みは高めに出やすい",
    }


def main(argv=None):
    """CLI の入口。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["gate", "count", "expect"])
    command = parser.parse_args(argv).command
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, list if command == "count" else dict):
            raise InputError("JSON の形が違います")
        result = {"gate": gate, "count": count, "expect": expect}[command](data)
    except (ValueError, AttributeError, TypeError) as exc:
        print(f"入力の誤り: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if command == "gate" and not result["apply"] else 0


if __name__ == "__main__":
    sys.exit(main())
