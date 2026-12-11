#!/usr/bin/env python3
"""Slack の返信で承認された要件番号を、承認された順に 1 行ずつ出力する。

ボットが投稿した「提案: REQ-xxx」のメッセージのスレッドに、承認者が「進める」などと返信していたら、
その要件番号を承認済みとみなす。

必要な環境変数:
  SLACK_BOT_TOKEN    Bot トークン。権限 channels:history（非公開チャンネルなら groups:history）が要る
  SLACK_CHANNEL_ID   提案を投稿したチャンネルの ID
  SLACK_APPROVER_ID  承認できる人の Slack メンバー ID。空ならば何も出力しない
任意:
  SLACK_LOOKBACK_DAYS  さかのぼる日数（既定 5）
  SLACK_API_BASE       API の宛先（テスト用。既定は https://slack.com/api）

Slack の返信は外部から入る値なので、出力する番号は形式を確かめてからにする。
通信や権限の失敗では、何も出力せずに終了コード 0 で終わる（夜間実装を止めないため）。
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

# 提案は投稿の最後の行に付く。レポートの本文に同じ書き出しの行があっても、最後の 1 つだけを使う。
PROPOSAL = re.compile(r"^提案: (REQ-[A-Z]+-[0-9]+)", re.M)
APPROVE = re.compile(
    r"^\s*(進める|進めて|進めます|進めてください|進めてね|OK|ok|Ok|はい|お願い|お願いします|やって|やってください)"
    r"\s*[。.!！]*\s*$"
)


def call(base, token, method, params):
    url = f"{base}/{method}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=20) as res:
        data = json.load(res)
    if not data.get("ok"):
        raise RuntimeError(f"{method}: {data.get('error')}")
    return data


def pages(base, token, method, params, key, max_pages=5):
    """next_cursor をたどって、key のリストをつなげて返す。"""
    items, cursor = [], ""
    for _ in range(max_pages):
        q = dict(params, **({"cursor": cursor} if cursor else {}))
        data = call(base, token, method, q)
        items += data.get(key, [])
        cursor = (data.get("response_metadata") or {}).get("next_cursor", "")
        if not cursor:
            break
    return items


def warn(message):
    print(f"::warning::[slack-approved] {message}", file=sys.stderr)


def approved_ids(base, token, channel, approver, lookback_days):
    # 自分のボットの投稿だけを提案として扱う。別のボットや Webhook の投稿は無視する。
    own_bot = call(base, token, "auth.test", {}).get("bot_id")
    oldest = time.time() - lookback_days * 86400
    messages = pages(base, token, "conversations.history",
                     {"channel": channel, "oldest": f"{oldest:.6f}", "limit": 200}, "messages")
    found = []  # (承認の時刻, 要件番号)
    for msg in messages:
        if not msg.get("bot_id") or (own_bot and msg.get("bot_id") != own_bot):
            continue
        proposals = PROPOSAL.findall(msg.get("text", ""))
        if not proposals or not msg.get("reply_count"):
            continue
        try:
            replies = pages(base, token, "conversations.replies",
                            {"channel": channel, "ts": msg["ts"], "limit": 100}, "messages")
        except Exception as e:  # 1 件の失敗で、ほかの承認を捨てない。
            warn(f"スレッドの読み取りに失敗: {e}")
            continue
        # 承認者の返信のうち、最後の 1 件で決める。あとから「やめる」と返せば、取り消せる。
        mine = [r for r in replies
                if r.get("ts") != msg["ts"] and r.get("user") == approver]
        if mine and APPROVE.match(mine[-1].get("text", "")):
            found.append((float(mine[-1]["ts"]), proposals[-1]))
    result = []
    for _, req_id in sorted(found):
        if req_id not in result:
            result.append(req_id)
    return result


def main():
    token = os.environ.get("SLACK_BOT_TOKEN", "")
    channel = os.environ.get("SLACK_CHANNEL_ID", "")
    approver = os.environ.get("SLACK_APPROVER_ID", "")
    if not (token and channel and approver):
        return 0
    base = os.environ.get("SLACK_API_BASE", "https://slack.com/api")
    try:
        days = float(os.environ.get("SLACK_LOOKBACK_DAYS", "5"))
        ids = approved_ids(base, token, channel, approver, days)
    except Exception as e:  # 失敗しても、夜間実装は止めない。
        warn(f"読み取りに失敗: {e}")
        return 0
    for req_id in ids:
        print(req_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
