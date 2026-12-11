#!/usr/bin/env python3
"""進捗の正本（Docs/phase-status.md）の「現在のフェーズ」から、現在地を 1 行で出力する。

見出しの次にある最初の文を使い、強調の記号とコードの記号、括弧のあとの補足を取り除く。
見つからないときは、何も出力しない。

使い方（リポジトリのルートで）:
    python3 scripts/ci/current-phase.py
"""
import re

MAX_LEN = 70


def main():
    with open("Docs/phase-status.md", encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"^## 現在のフェーズ\s*\n+(.+)$", text, re.M)
    line = m.group(1) if m else ""
    line = re.sub(r"\*\*|`", "", line)
    line = re.sub(r"[（(].*$", "", line)
    print(line.strip()[:MAX_LEN])


if __name__ == "__main__":
    main()
