#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scan_docs.py — docs-architect 机器盘点与校验（Python 3.11 标准库，零依赖）。

用法：
  python scripts/scan_docs.py inventory --root . --out docs/manifest.yaml
  python scripts/scan_docs.py check --root . --manifest docs/manifest.yaml

退出码：0 通过 / 1 有漂移、死链或重复 / 2 根不存在或越界。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
SPEC_DIRS = ("docs/specs", "ship-it/docs/specs")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")
DUP_MIN = 80
DUP_ALLOW = ("docs/reviews/", "templates/")
LIVE_DOCS = ("README.md", "docs/README.md", "docs/ARCHIVE.md", "docs/backlog.md",
             "docs/deploy-runbook.md", "docs/templates/")


FILE_ATTRIBUTE_REPARSE_POINT = 0x400


def _is_link_like(path: Path) -> bool:
    """符号链接 / junction 判定（Python 3.11 兼容，失败时按链接处理）。"""
    try:
        if path.is_symlink():
            return True
        st = os.stat(path, follow_symlinks=False)
    except OSError:
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT)


def repo_root() -> Path:
    cur = Path.cwd()
    for candidate in [cur] + list(cur.parents):
        if (candidate / ".git").exists():
            return candidate
    return cur


def resolve_root(raw: str) -> tuple[Path | None, str]:
    try:
        root = Path(raw).expanduser().resolve()
    except OSError as exc:
        return None, "路径解析失败：%s" % exc
    if not root.is_dir():
        return None, "根不存在或不是目录：%s" % root
    base = repo_root().resolve()
    try:
        root.relative_to(base)
    except ValueError:
        return None, "根越界：%s 不在仓库根 %s 之下" % (root, base)
    return root, ""


def iter_files(root: Path, warnings: list[str]) -> list[Path]:
    files: list[Path] = []
    readme = root / "README.md"
    if readme.is_file():
        if _is_link_like(readme):
            warnings.append("跳过链接：README.md")
        else:
            files.append(readme)
    docs = root / "docs"
    if docs.is_dir():
        if _is_link_like(docs):
            warnings.append("跳过链接目录：docs")
            docs = None
    if docs is not None and docs.is_dir():
        for dirpath, dirnames, filenames in os.walk(docs):
            here = Path(dirpath)
            keep = []
            for name in dirnames:
                child = here / name
                if child.name == "board":
                    continue
                if _is_link_like(child):
                    warnings.append("跳过链接目录：%s" % child.relative_to(root).as_posix())
                    continue
                keep.append(name)
            dirnames[:] = keep
            for name in filenames:
                child = here / name
                if here == docs and name == "manifest.yaml":
                    continue
                if child.suffix.lower() not in (".md", ".yaml", ".yml"):
                    continue
                if _is_link_like(child):
                    warnings.append("跳过链接：%s" % child.relative_to(root).as_posix())
                    continue
                files.append(child)
    for rel in SPEC_DIRS:
        spec_dir = root / rel
        if spec_dir.is_dir() and (docs is None or spec_dir.resolve() != docs.resolve()):
            ancestors = [root / "docs", root / "ship-it" / "docs", root / "ship-it"]
            if any(_is_link_like(item) for item in ancestors if item.exists() or item.is_symlink()):
                warnings.append("跳过链接目录：%s（祖先为链接）" % rel)
                continue
            if _is_link_like(spec_dir):
                warnings.append("跳过链接目录：%s" % rel)
                continue
            for item in spec_dir.glob("*.md"):
                if item.is_file() and not _is_link_like(item):
                    files.append(item)
    return sorted(set(files))


def read_text(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    return text, "\ufffd" in text


def parse_frontmatter(text: str) -> dict:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fm = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            fm[key.strip()] = value.strip().strip('"').strip("'")
    return fm


def doc_id(rel: str) -> str:
    base = re.sub(r"\.(md|ya?ml)$", "", rel.replace("\\", "/"), flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")


def collect(root: Path) -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    docs = []
    for path in iter_files(root, warnings):
        rel = path.relative_to(root).as_posix()
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > MAX_BYTES:
            warnings.append("跳过 >2MB 文件：%s" % rel)
            continue
        text, bad = read_text(path)
        if bad:
            warnings.append("非 UTF-8 已替换：%s" % rel)
        headings = [m.group(2).strip() for m in (HEAD_RE.match(line) for line in text.splitlines()) if m]
        links = []
        for target in LINK_RE.findall(text):
            target = target.strip().split("#", 1)[0]
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            links.append(target)
        docs.append({
            "id": doc_id(rel),
            "path": rel,
            "bytes": size,
            "lines": text.count("\n") + (0 if text.endswith("\n") else 1),
            "headings": headings[:20],
            "frontmatter": parse_frontmatter(text),
            "links": links,
            "inbound": 0,
            "orphan": False,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "mtime": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds"),
            "norm": re.sub(r"\s+", " ", text).strip().lower(),
        })
    by_path = {d["path"]: d for d in docs}
    for doc in docs:
        for target in doc["links"]:
            resolved = os.path.normpath(os.path.join(os.path.dirname(doc["path"]), target)).replace("\\", "/")
            if resolved in by_path and resolved != doc["path"]:
                by_path[resolved]["inbound"] += 1
    for doc in docs:
        index_like = doc["path"] in ("README.md", "docs/README.md")
        archived = doc["path"].startswith(("docs/specs/", "docs/reviews/", "docs/board/"))
        doc["orphan"] = bool(doc["inbound"] == 0 and not index_like and not archived)
    return docs, warnings


def duplicates(docs: list[dict]) -> list[dict]:
    groups: dict[str, list[str]] = {}
    for doc in docs:
        if len(doc["norm"]) < DUP_MIN:
            continue
        if any(doc["path"].startswith(prefix) for prefix in DUP_ALLOW):
            continue
        groups.setdefault(doc["sha256"], []).append(doc["path"])
    return [{"sha256": key, "paths": sorted(paths)} for key, paths in groups.items() if len(paths) >= 2]


def cmd_inventory(args) -> int:
    root, error = resolve_root(args.root)
    if root is None:
        print(error, file=sys.stderr)
        return 2
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out = out.resolve()
    if out.is_dir():
        print("--out 不能是目录：%s" % out, file=sys.stderr)
        return 2
    try:
        out.relative_to(root)
    except ValueError:
        print("--out 必须位于 root 内：%s" % out, file=sys.stderr)
        return 2
    docs, warnings = collect(root)
    payload = {
        "version": 1,
        "root": str(root),
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "docs": [{k: v for k, v in doc.items() if k != "norm"} for doc in docs],
        "duplicates": duplicates(docs),
        "warnings": warnings,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote %s（%d 文件，%d 组重复）" % (out, len(docs), len(payload["duplicates"])))
    return 0


def load_manifest(root: Path, raw: str) -> tuple[dict | None, str]:
    path = Path(raw)
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None, "manifest 越界：%s" % path
    if not path.is_file():
        return None, "manifest 不存在：%s" % path
    if path.stat().st_size > MAX_BYTES:
        return None, "manifest 超过 2MB：%s" % path
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, "manifest 读取失败：%s" % exc
    if not isinstance(data, dict) or not isinstance(data.get("docs"), list):
        return None, "manifest 结构非法：需要对象且含 docs 数组"
    if any(not isinstance(item, dict) or not isinstance(item.get("path"), str) for item in data["docs"]):
        return None, "manifest 结构非法：docs 每项必须是含 path 的对象"
    return data, ""


def cmd_check(args) -> int:
    root, error = resolve_root(args.root)
    if root is None:
        print(error, file=sys.stderr)
        return 2
    manifest, error = load_manifest(root, args.manifest)
    if manifest is None:
        print(error, file=sys.stderr)
        return 1
    docs, warnings = collect(root)
    by_path = {d["path"]: d for d in docs}
    listed = {d.get("path"): d for d in manifest.get("docs", []) if isinstance(d, dict)}
    missing = sorted(set(listed) - set(by_path))
    extra = sorted(set(by_path) - set(listed))
    dead_live = []
    dead_hist = []
    for doc in docs:
        for target in doc["links"]:
            resolved = os.path.normpath(os.path.join(os.path.dirname(doc["path"]), target)).replace("\\", "/")
            escapes = resolved.startswith("../") or resolved.startswith("/") or target.startswith(("/", "\\"))
            if escapes:
                if doc["path"].startswith(LIVE_DOCS):
                    dead_live.append((doc["path"], target))
                else:
                    dead_hist.append((doc["path"], target))
                continue
            if resolved not in by_path and not (root / resolved).exists():
                if doc["path"].startswith(LIVE_DOCS):
                    dead_live.append((doc["path"], target))
                else:
                    dead_hist.append((doc["path"], target))
    orphans = [d["path"] for d in docs if d["orphan"]]
    dups = duplicates(docs)
    failed = False
    if missing:
        failed = True
        print("清单缺文件：%s" % "、".join(missing))
    if extra:
        failed = True
        print("清单多文件：%s" % "、".join(extra))
    for path, target in dead_live:
        failed = True
        print("死链：%s -> %s" % (path, target))
    for path, target in dead_hist:
        print("WARN 历史文档死链（不计失败）：%s -> %s" % (path, target))
    if orphans:
        failed = True
        print("孤儿（无入链）：%s" % "、".join(orphans))
    for group in dups:
        failed = True
        print("重复内容：%s" % "、".join(group["paths"]))
    for warning in warnings:
        print("WARN %s" % warning)
    if failed:
        print("结果：FAIL（清单漂移/死链/重复）")
        return 1
    print("结果：PASS（%d 文件，%d 死链，%d 组重复）" % (len(docs), len(dead_live), len(dups)))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="docs-architect 文档盘点与校验")
    sub = parser.add_subparsers(dest="command", required=True)
    inv = sub.add_parser("inventory", help="生成机器清单")
    inv.add_argument("--root", default=".")
    inv.add_argument("--out", default="docs/manifest.yaml")
    chk = sub.add_parser("check", help="校验清单与链接")
    chk.add_argument("--root", default=".")
    chk.add_argument("--manifest", default="docs/manifest.yaml")
    args = parser.parse_args(argv)
    return cmd_inventory(args) if args.command == "inventory" else cmd_check(args)


if __name__ == "__main__":
    sys.exit(main())
