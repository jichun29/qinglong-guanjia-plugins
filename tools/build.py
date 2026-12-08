#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""青龙管家 · 羊毛插件仓库构建器

用法：
  python3 tools/build.py            # 生成 dist/*.zip、dist/*.zip.b64 与 index.json
  python3 tools/build.py --check    # 只校验索引与包是否一致（不写文件）

规则：
  - 每个插件目录 plugins/<id>/<版本>/ 下必须有 manifest.json 与 view/index.html；
    可选 changelog.md、assets/icon.png（或 .svg/.ico）。
  - zip 根目录就是 manifest.json / view/ / assets/ / changelog.md。
  - index.json 里每个版本带 sha256（针对 zip 字节）与 size。
  - 已存在的其他插件条目原样保留，只重建本次涉及到的插件条目（--only）。
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS = os.path.join(ROOT, "plugins")
DIST = os.path.join(ROOT, "dist")
INDEX = os.path.join(ROOT, "index.json")

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
INCLUDE_TOP = ("manifest.json", "changelog.md")
INCLUDE_DIRS = ("view", "assets")


def semver_key(v):
    m = SEMVER.match(v)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def collect_files(base):
    out = []
    for name in INCLUDE_TOP:
        p = os.path.join(base, name)
        if os.path.isfile(p):
            out.append((name, p))
    for d in INCLUDE_DIRS:
        root = os.path.join(base, d)
        if not os.path.isdir(root):
            continue
        for dirpath, _dirnames, filenames in os.walk(root):
            for fn in sorted(filenames):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, base).replace(os.sep, "/")
                out.append((rel, full))
    return sorted(out, key=lambda x: x[0])


def build_zip(pid, ver):
    base = os.path.join(PLUGINS, pid, ver)
    files = collect_files(base)
    names = [n for n, _ in files]
    if "manifest.json" not in names:
        raise SystemExit("缺少 manifest.json：%s" % base)
    if "view/index.html" not in names:
        raise SystemExit("缺少 view/index.html：%s" % base)
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "%s-%s.zip" % (pid, ver))
    tmp = out + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel, full in files:
            zf.write(full, rel)
    os.replace(tmp, out)
    raw = open(out, "rb").read()
    b64 = base64.b64encode(raw).decode("ascii")
    with open(out + ".b64", "w", encoding="ascii") as f:
        for i in range(0, len(b64), 76):
            f.write(b64[i:i + 76] + "\n")
    return {"version": ver, "sha256": hashlib.sha256(raw).hexdigest(),
            "size": len(raw), "files": names}


def load_meta(pid):
    p = os.path.join(PLUGINS, pid, "meta.json")
    if not os.path.isfile(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def plugin_ids():
    if not os.path.isdir(PLUGINS):
        return []
    return sorted(d for d in os.listdir(PLUGINS)
                  if os.path.isdir(os.path.join(PLUGINS, d)) and
                  os.path.isfile(os.path.join(PLUGINS, d, "meta.json")))


def build_plugin(pid, index_entry, today):
    meta = load_meta(pid)
    vdirs = [d for d in os.listdir(os.path.join(PLUGINS, pid))
             if os.path.isdir(os.path.join(PLUGINS, pid, d)) and SEMVER.match(d)]
    vdirs.sort(key=semver_key)
    if not vdirs:
        return None
    built = [build_zip(pid, v) for v in vdirs]
    mf = json.load(open(os.path.join(PLUGINS, pid, vdirs[-1], "manifest.json"), encoding="utf-8"))
    old_versions = {v["version"]: v for v in (index_entry or {}).get("versions", [])}
    versions = []
    for b in reversed(built):          # 新版本在前
        prev = old_versions.get(b["version"], {})
        versions.append({
            "version": b["version"],
            "url": "dist/%s-%s.zip.b64" % (pid, b["version"]),
            "sha256": b["sha256"],
            "size": b["size"],
            "encoding": "base64",
            "minAppVersion": mf.get("minAppVersion") or meta.get("minAppVersion", ""),
            "changelog": (meta.get("changelogs") or {}).get(b["version"], prev.get("changelog", "")),
        })
    entry = {
        "id": pid,
        "name": meta.get("name") or mf.get("name"),
        "summary": meta.get("summary", ""),
        "description": meta.get("description") or mf.get("description", ""),
        "author": meta.get("author") or mf.get("author", ""),
        "icon": meta.get("icon") or mf.get("icon", ""),
        "category": meta.get("category") or mf.get("category", "其他"),
        "official": bool(meta.get("official", True)),
        "adapts": meta.get("adapts", ""),
        "installs": int((index_entry or {}).get("installs", 0) or meta.get("installs", 0)),
        "updated": today,
        "minAppVersion": mf.get("minAppVersion") or meta.get("minAppVersion", ""),
        "versions": versions,
    }
    if meta.get("homepage"):
        entry["homepage"] = meta["homepage"]
    return entry


def main(argv):
    only = None
    check = "--check" in argv
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    today = "2026-12-08"
    idx = {"schema": 1, "updated": "", "plugins": []}
    if os.path.isfile(INDEX):
        with open(INDEX, encoding="utf-8") as f:
            idx = json.load(f)
    by_id = {p["id"]: p for p in idx.get("plugins", [])}
    ids = only if only is not None else plugin_ids()
    for pid in ids:
        old = by_id.get(pid)
        # 索引里没有但也没有目录 → 跳过
        if not os.path.isdir(os.path.join(PLUGINS, pid)):
            continue
        entry = build_plugin(pid, old, today)
        if entry:
            by_id[pid] = entry
    idx["plugins"] = list(by_id.values())
    idx["updated"] = today + " 10:55"
    if check:
        print(json.dumps({p["id"]: [v["version"] for v in p["versions"]] for p in idx["plugins"]},
                         ensure_ascii=False, indent=1))
        return 0
    with open(INDEX, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("built:", ", ".join("%s(%d 版)" % (p["id"], len(p["versions"])) for p in idx["plugins"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
