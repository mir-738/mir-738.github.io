#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 music/index.html 的 jsDelivr 地址钉到当前提交，避免新歌被 CDN 缓存卡住。"""

from __future__ import annotations

import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "music", "index.html")
SHA_RE = re.compile(
    r"(https://gcore\.jsdelivr\.net/gh/mir-738/mir-738\.github\.io@)[0-9a-fA-F]{40}(/music/)"
)
MAIN_URL = "https://gcore.jsdelivr.net/gh/mir-738/mir-738.github.io@main/music/"


def current_sha() -> str:
    return subprocess.check_output(["git", "-C", HERE, "rev-parse", "HEAD"], text=True).strip()


def main() -> int:
    sha = current_sha()
    with open(PAGE, encoding="utf-8") as fh:
        html = fh.read()
    if SHA_RE.search(html):
        updated = SHA_RE.sub(lambda m: m.group(1) + sha + m.group(2), html)
    elif MAIN_URL in html:
        updated = html.replace(
            MAIN_URL,
            "https://gcore.jsdelivr.net/gh/mir-738/mir-738.github.io@" + sha + "/music/",
        )
    else:
        print("music/index.html 里没找到 jsDelivr 地址，跳过")
        return 0
    if updated == html:
        print("CDN 已经指向当前提交 " + sha[:8])
        return 0
    with open(PAGE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(updated)
    print("CDN 已指向当前提交 " + sha[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
