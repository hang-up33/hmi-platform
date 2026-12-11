#!/usr/bin/env python3
"""次に進めてよさそうな要件を、未実装の中から 1 つ選んで、提案の 1 行を出力する。

Slack の通知が「動きなし」だけにならないように、通知の末尾へ足す文章を作る。
- 対象：Docs/requirements/ で状態が「未実装」の要件。
- 除く：他の要件と「同一」とされているもの、実機や配備が要るもの、Docs/nightly-queue.md にすでにあるもの。
- 選び方：毎回ランダム。環境変数 SUGGEST_SEED を指定すると、結果が固定される（テスト用）。
- 候補が無いときは、何も出力しない。

使い方（リポジトリのルートで）:
    python3 scripts/ci/suggest-next.py
"""
import glob
import os
import random
import re
import sys

ROW = re.compile(r"^\|\s*(REQ-[A-Z]+-\d+)\s*\|(.*)$")
MAX_TEXT = 56
# 実機や、ボードへの配備が要る要件は、夜間の自動実装に向かないので、提案しない。
HARDWARE_WORDS = ("実機", "クロスビルド", "ブート", "image に")
# 状態欄にこの語がある要件は、ほかの要件と一緒に実装するものなので、単独では提案しない。
LINKED_WORDS = ("同一", "連動", "維持")


def queued_ids(path):
    ids = set()
    if not os.path.exists(path):
        return ids
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^- (REQ-[A-Z]+-\d+)", line)
            if m:
                ids.add(m.group(1))
    return ids


def candidates(req_dir, queue_path):
    excluded = queued_ids(queue_path)
    found = []
    for path in sorted(glob.glob(os.path.join(req_dir, "[0-9]*.md"))):
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = ROW.match(line.rstrip("\n"))
                if not m:
                    continue
                req_id = m.group(1)
                cols = [c.strip() for c in m.group(2).split("|")]
                # 列：要件の文、優先度、状態
                if len(cols) < 3:
                    continue
                text, priority, status = cols[0], cols[1], cols[2]
                if "未実装" not in status or any(w in status for w in LINKED_WORDS):
                    continue
                if any(w in text for w in HARDWARE_WORDS) or req_id in excluded:
                    continue
                found.append((req_id, text, priority))
    return found


def shorten(text):
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"[*_~]", "", text)
    return text if len(text) <= MAX_TEXT else text[: MAX_TEXT - 1] + "…"


def main():
    root = os.getcwd()
    items = candidates(os.path.join(root, "Docs", "requirements"),
                       os.path.join(root, "Docs", "nightly-queue.md"))
    if not items:
        return 0
    seed = os.environ.get("SUGGEST_SEED")
    rng = random.Random(seed) if seed else random.Random()
    req_id, text, priority = rng.choice(items)
    print(f"提案: {req_id}「{shorten(text)}」（優先度 {priority}）を、次に進めますか？"
          f" 進める場合は、Docs/nightly-queue.md に番号を足すと、夜間に実装します。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
