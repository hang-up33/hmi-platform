#!/usr/bin/env python3
"""進捗の正本（Docs/phase-status.md）の「現在のフェーズ」から、現在地を 1 行で出力する。

見出しの次の行から、最初の文（「。」まで）を取り出す。
強調・コード・引用・箇条書きの記号と、リンクの記法、全角括弧の補足を取り除く。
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
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
    line = re.sub(r"\*\*|`", "", line)
    line = re.sub(r"^\s*(>|-|\*)\s*", "", line)
    line = re.sub(r"（[^）]*）", "", line)
    line = line.split("。")[0].strip()
    if len(line) > MAX_LEN:
        line = line[: MAX_LEN - 1] + "…"
    print(line)


if __name__ == "__main__":
    main()
