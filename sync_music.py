#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 D:\\歌曲 同步到博客的 music/songs，并更新 music/index.html 里的歌单。

用法：
    python sync_music.py              真正同步
    python sync_music.py --dry-run    只看会加/删哪些歌，不动文件
    python sync_music.py --src "E:\\music"

规则：
- D:\\歌曲 是唯一歌源：新增的会复制到 music/songs，源里删掉的也会从站点删掉。
- 显示名规则同以前：`歌名 - 歌手.mp3` 只显示歌名，前面的 01. 序号也会去掉。
- 源文件夹不存在或一首歌都没有时会直接退出，避免误删站点上的歌。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "music", "songs")
PAGE = os.path.join(HERE, "music", "index.html")
DEFAULT_SRC = r"D:\歌曲"

AUDIO_EXTS = {
    ".mp3", ".flac", ".m4a", ".aac", ".wav", ".ogg", ".oga", ".opus",
    ".wma", ".ape", ".aif", ".aiff", ".alac", ".mp4",
}
SKIP_DIRS = {"$RECYCLE.BIN", "System Volume Information", "@eaDir", "__MACOSX"}
TRACK_NO = re.compile(r"^\s*\[?\d{1,3}\]?\s*[.\-_、．:：]\s*")


def display_title(stem: str) -> str:
    """把「01. 歌名 - 歌手」收拾成只有歌名。"""
    title = stem.strip()
    title = TRACK_NO.sub("", title)
    if " - " in title:
        head, tail = title.rsplit(" - ", 1)
        if head.strip() and tail.strip():
            title = head.strip()
    return title or stem.strip()


def scan(root: str) -> dict[str, str]:
    """返回 {相对路径: 绝对路径}，只收音频文件。"""
    found: dict[str, str] = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS]
        for name in files:
            if name.startswith("."):
                continue
            if os.path.splitext(name)[1].lower() not in AUDIO_EXTS:
                continue
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            found[rel] = full
    return found


def same_file(a: str, b: str) -> bool:
    try:
        sa, sb = os.stat(a), os.stat(b)
    except OSError:
        return False
    if sa.st_size != sb.st_size:
        return False
    return abs(sa.st_mtime - sb.st_mtime) <= 2


def build_library(files: list[str]) -> list[dict]:
    tracks = []
    for rel in files:
        stem = os.path.splitext(os.path.basename(rel))[0]
        tracks.append(
            {
                "title": display_title(stem),
                "url": "songs/" + urllib.parse.quote(rel),
            }
        )
    tracks.sort(key=lambda track: track["title"].lower())
    return tracks


def update_page(library: list[dict]) -> bool:
    with open(PAGE, encoding="utf-8") as fh:
        html = fh.read()
    start_tag = '<script id="library" type="application/json">'
    start = html.index(start_tag) + len(start_tag)
    end = html.index("</script>", start)
    data = json.dumps(library, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    updated = html[:start] + data + html[end:]
    if updated == html:
        return False
    with open(PAGE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(updated)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="同步 D:\\歌曲 到博客的 music 目录")
    parser.add_argument("--src", default=os.environ.get("MUSIC_SRC", DEFAULT_SRC))
    parser.add_argument("--dry-run", action="store_true", help="只看变化，不动文件")
    args = parser.parse_args()

    src = os.path.abspath(args.src)
    if not os.path.isdir(src):
        print("找不到歌曲文件夹：" + src)
        return 1
    src_files = scan(src)
    if not src_files:
        print("歌曲文件夹里没有音频：" + src)
        return 1
    dst_files = scan(DEST) if os.path.isdir(DEST) else {}

    to_add = sorted(set(src_files) - set(dst_files))
    to_remove = sorted(set(dst_files) - set(src_files))
    to_update = sorted(
        rel for rel in (set(src_files) & set(dst_files)) if not same_file(src_files[rel], dst_files[rel])
    )

    print("源文件夹：" + src)
    print("源里有 %d 首，站点里有 %d 首" % (len(src_files), len(dst_files)))
    if to_add:
        print("新增 %d 首：" % len(to_add))
        for rel in to_add:
            print("  + " + rel + "  → 歌名「" + display_title(os.path.splitext(os.path.basename(rel))[0]) + "」")
    if to_remove:
        print("移除 %d 首：" % len(to_remove))
        for rel in to_remove:
            print("  - " + rel)
    if to_update:
        print("更新 %d 首：" % len(to_update))
        for rel in to_update:
            print("  ~ " + rel)
    if not (to_add or to_remove or to_update):
        print("歌曲没有变化。")

    if args.dry_run:
        print("（--dry-run：只检查，不动文件）")
        return 0

    os.makedirs(DEST, exist_ok=True)
    for rel in to_add + to_update:
        target = os.path.join(DEST, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(src_files[rel], target)
        print("复制 " + rel)
    dest_abs = os.path.abspath(DEST)
    for rel in to_remove:
        target = os.path.join(DEST, rel)
        if os.path.isfile(target):
            os.remove(target)
            print("删除 " + rel)
        parent = os.path.dirname(target)
        while os.path.abspath(parent).startswith(dest_abs + os.sep):
            try:
                os.rmdir(parent)
            except OSError:
                break
            parent = os.path.dirname(parent)

    library = build_library(sorted(src_files))
    changed = update_page(library)
    print("歌单已写入 music/index.html（%d 首）%s" % (len(library), "" if changed else "，内容没变"))
    total = sum(os.path.getsize(src_files[rel]) for rel in src_files)
    print("完成：%d 首，共 %.1f MB" % (len(src_files), total / 1024 / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
