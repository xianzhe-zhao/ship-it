#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_quality.py — v7.0.0 整合重构静态质量闸门（C1–C7，仅 Python 标准库）。

用法：
    python ship-it/scripts/check_quality.py --root . [--only hallucination|links|encoding|secrets|eol|version] [--json]

退出码：0 = 全部通过；1 = 有失败项；2 = 参数错误（--only 非法值）。

六项检查（默认全跑，--only 可单跑）：
    hallucination  C2 未实证表述（最新/已覆盖/全部支持/完全支持/一定/绝对/100%/已验证）
    links          C3 相对链接死链（跳过 http(s)/mailto/# 与代码块）
    encoding       C4 UTF-8 / U+FFFD（>5MB 跳过并 WARN）
    secrets        C5 疑似密钥（tests/ 下 EXAMPLE/FAKE/dummy 值豁免）
    eol            C6 CRLF（.ps1 豁免）
    version        C7 版本四处一致（SKILL / 两份 CHANGELOG / README 两处）

扫描范围（v7.0.0）：只验证**产品文件**——**git 跟踪**（`git ls-files`，非 git 目录降级为遍历）、
且不在以下排除目录下的文件：
  - `docs/`：开发过程记录（public 仓不发布，CI 不验证过程记录）
  - `ship-it/board/example/`：看板 demo fixture，`gen-board.mjs` 生成物（手改会被下次生成覆盖）
  - `.dsh-project-memory/`：DSH 运行时记忆库
  - `tmp/`：本地临时产物
  - `node_modules/`：第三方依赖
因此 C4/C6 的「被 git 跟踪的文本文件」在本实现中限定为产品文件。

注意（tracked-only 特性）：**未跟踪的新文件不会被扫描**。CI 在 checkout 后运行，文件全部 tracked，
因此 CI 结论可靠；本地自测（尤其是新增/修改文件后）应先 `git add -A`（或 `git add <文件>`）再跑本脚本，
否则会出现「本地 PASS、CI FAIL」。tests/ 下的假密钥示例值必须含 EXAMPLE/FAKE/dummy 之一（C5 allowlist）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# B-116（#83）：用 bytes([...]) 构造，避免源文件自身被 CRLF 化时匹配不到
CRLF_BYTES = bytes([13, 10])
LF_BYTES = bytes([10])

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover - 老环境无 reconfigure
        pass

CHECKS = ("hallucination", "links", "encoding", "secrets", "eol", "version", "test_version_literal")
PRODUCT_EXCLUDE_PREFIXES = (
    "docs/",  # 开发过程记录（public 仓不发布）
    "ship-it/board/example/",  # 看板 demo fixture，gen-board.mjs 生成物
    ".dsh-project-memory/",
    "tmp/",
    "node_modules/",
    ".git/",
)
TEXT_EXTS = {".md", ".py", ".mjs", ".json", ".yaml", ".yml", ".txt", ".html", ".ps1", ".sh"}
MD_EXT = ".md"
MAX_BYTES = 5 * 1024 * 1024  # C4：>5MB 跳过并 WARN

# C2：未实证表述词表（固定字符串，无正则回溯风险）
HALLUCINATION_WORDS = ("最新", "已覆盖", "全部支持", "完全支持", "一定", "绝对", "100%", "已验证")
HALLUCINATION_RE = re.compile("|".join(re.escape(word) for word in HALLUCINATION_WORDS))

# C3：Markdown 相对链接 [text](path)；有界量词防 ReDoS
LINK_RE = re.compile(r"\[[^\]\n]{0,200}\]\(([^()\s]{1,300})\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE_RE = re.compile(r"`[^`\n]{0,200}`")

# C5：密钥模式（固定前缀 + 有界量词，1MB 文本压测 < 1 秒）
SECRET_PATTERNS = (
    ("GitHub token", re.compile(r"ghp_[A-Za-z0-9]{20,64}")),
    ("GitHub PAT", re.compile(r"github_pat_[A-Za-z0-9_]{20,100}")),
    ("OpenAI key", re.compile(r"sk-[A-Za-z0-9]{16,128}")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("私钥头", re.compile(r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY-----")),
    ("password 赋值", re.compile(r"password\s*=\s*['\"][^'\"]{8,128}['\"]")),
)
SECRET_ALLOW_TOKENS = ("EXAMPLE", "FAKE", "dummy")

# C7：版本来源
SEMVER_RE = re.compile(r"(?<![\d.])(\d+\.\d+\.\d+)(?![\d.])")
FRONT_VERSION_RE = re.compile(r"(?m)^version:\s*(\d+\.\d+\.\d+)\s*$")
CHANGELOG_VERSION_RE = re.compile(r"(?m)^##\s*v?(\d+\.\d+\.\d+)")


def run_git(root: Path, args):
    try:
        proc = subprocess.run(
            ["git", "-C", str(root)] + list(args),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            encoding="utf-8", errors="replace",
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def tracked_files(root: Path) -> list[str]:
    """git 跟踪的文件（相对 root、posix 分隔）；非 git 目录降级为遍历。"""
    out = run_git(root, ["ls-files", "-z"])
    if out is not None:
        return sorted(item.replace("\\", "/") for item in out.split("\x00") if item.strip())
    files = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [name for name in dirs if name not in (".git", "__pycache__", "node_modules")]
        for name in names:
            rel = Path(base, name).relative_to(root).as_posix()
            files.append(rel)
    return sorted(files)


def is_product(rel: str) -> bool:
    path = rel.replace("\\", "/").lstrip("./")
    return not any(path.startswith(prefix) for prefix in PRODUCT_EXCLUDE_PREFIXES)


def read_text_file(root: Path, rel: str):
    """返回 (text, warning)；超 5MB 或读失败返回 (None, warning)。"""
    path = root / rel
    try:
        size = path.stat().st_size
    except OSError as exc:
        return None, "%s: 读取失败（%s）" % (rel, exc)
    if size > MAX_BYTES:
        return None, "%s: 超过 5MB，跳过" % rel
    try:
        return path.read_text(encoding="utf-8"), None
    except UnicodeDecodeError:
        return None, None  # 由 encoding 检查单独判
    except OSError as exc:
        return None, "%s: 读取失败（%s）" % (rel, exc)


def product_files(root: Path, suffix: str | None = None) -> list[str]:
    files = [rel for rel in tracked_files(root) if is_product(rel)]
    if suffix is not None:
        files = [rel for rel in files if Path(rel).suffix.lower() == suffix]
    return files


# ---------------------------------------------------------------------------
# C2 幻觉检测
# ---------------------------------------------------------------------------

def check_hallucination(root: Path) -> tuple[list[dict], list[str]]:
    failures: list[dict] = []
    warnings: list[str] = []
    for rel in product_files(root, MD_EXT):
        text, warning = read_text_file(root, rel)
        if warning:
            warnings.append(warning)
        if text is None:
            continue
        in_fence = False
        for index, line in enumerate(text.splitlines(), 1):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence or line.lstrip().startswith(">"):
                continue
            for match in HALLUCINATION_RE.finditer(line):
                failures.append({
                    "check": "hallucination",
                    "file": rel,
                    "line": index,
                    "reason": "未实证表述 '%s'" % match.group(0),
                })
    return failures, warnings


# ---------------------------------------------------------------------------
# C3 链接有效性
# ---------------------------------------------------------------------------

def check_links(root: Path) -> tuple[list[dict], list[str]]:
    failures: list[dict] = []
    warnings: list[str] = []
    root_real = Path(os.path.realpath(str(root)))
    for rel in product_files(root, MD_EXT):
        if rel.startswith("docs/reviews/"):
            continue  # C3 不变式：历史报告跳过（产品范围已排除 docs/，此判断保留给 fixture）
        text, warning = read_text_file(root, rel)
        if warning:
            warnings.append(warning)
        if text is None:
            continue
        in_fence = False
        for index, line in enumerate(text.splitlines(), 1):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            scan_line = INLINE_CODE_RE.sub("", line)
            for match in LINK_RE.finditer(scan_line):
                target = match.group(1).strip()
                if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                if target.startswith("<") and target.endswith(">"):
                    target = target[1:-1].strip()
                target = target.split("#", 1)[0].strip()
                if not target:
                    continue
                candidate = Path(os.path.realpath(str((root / rel).parent / target)))
                try:
                    candidate.relative_to(root_real)
                except ValueError:
                    # C3：越界只报「不存在」，不读取内容
                    failures.append({
                        "check": "links",
                        "file": rel,
                        "line": index,
                        "reason": "死链 '%s'（越出仓库根）" % match.group(1).strip(),
                    })
                    continue
                if not candidate.exists():
                    failures.append({
                        "check": "links",
                        "file": rel,
                        "line": index,
                        "reason": "死链 '%s'" % match.group(1).strip(),
                    })
    return failures, warnings


# ---------------------------------------------------------------------------
# C4 编码 / C6 行尾符 / C5 密钥
# ---------------------------------------------------------------------------

def iter_product_text_files(root: Path):
    for rel in product_files(root):
        if Path(rel).suffix.lower() not in TEXT_EXTS:
            continue
        path = root / rel
        try:
            if path.stat().st_size > MAX_BYTES:
                yield rel, None, "%s: 超过 5MB，跳过" % rel
                continue
            data = path.read_bytes()
        except OSError as exc:
            yield rel, None, "%s: 读取失败（%s）" % (rel, exc)
            continue
        yield rel, data, None


def check_encoding(root: Path) -> tuple[list[dict], list[str]]:
    failures: list[dict] = []
    warnings: list[str] = []
    for rel, data, warning in iter_product_text_files(root):
        if warning:
            warnings.append(warning)
        if data is None:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            failures.append({"check": "encoding", "file": rel, "line": 0,
                             "reason": "非 UTF-8"})
            continue
        if "\ufffd" in text:
            line = text[: text.index("\ufffd")].count("\n") + 1
            failures.append({"check": "encoding", "file": rel, "line": line,
                             "reason": "含 U+FFFD 替换符"})
    return failures, warnings


def check_eol(root: Path, fix: bool = False) -> tuple[list[dict], list[str]]:
    """C1（#83）：--fix 时自动把 CRLF 转 LF（.ps1 除外，C6 不变式）。"""
    failures: list[dict] = []
    warnings: list[str] = []
    for rel, data, warning in iter_product_text_files(root):
        if warning:
            warnings.append(warning)
        if data is None:
            continue
        if Path(rel).suffix.lower() == ".ps1":
            continue  # C6 不变式：PowerShell 允许 CRLF
        count = data.count(CRLF_BYTES)
        if count:
            if fix:
                # C2（#83）：只转行尾，不改内容。
                (root / rel).write_bytes(data.replace(CRLF_BYTES, LF_BYTES))
                continue
            failures.append({"check": "eol", "file": rel, "line": 0,
                             "reason": "含 CRLF（%d 处）" % count})
    return failures, warnings


def check_secrets(root: Path) -> tuple[list[dict], list[str]]:
    failures: list[dict] = []
    warnings: list[str] = []
    for rel, data, warning in iter_product_text_files(root):
        if warning:
            warnings.append(warning)
        if data is None:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue  # 编码问题由 encoding 检查报
        for line_no, line in enumerate(text.splitlines(), 1):
            for label, pattern in SECRET_PATTERNS:
                for match in pattern.finditer(line):
                    value = match.group(0)
                    if rel.startswith("tests/") and any(token in value for token in SECRET_ALLOW_TOKENS):
                        continue
                    failures.append({"check": "secrets", "file": rel, "line": line_no,
                                     "reason": "疑似密钥（%s）" % label})
    return failures, warnings


# ---------------------------------------------------------------------------
# C7 版本一致性
# ---------------------------------------------------------------------------

def check_version(root: Path) -> tuple[list[dict], list[str]]:
    failures: list[dict] = []
    warnings: list[str] = []
    sources: list[tuple[str, str]] = []

    def add(source: str, value: str | None):
        if value is None:
            failures.append({"check": "version", "file": source, "line": 0,
                             "reason": "缺少版本号"})
            return
        sources.append((source, value))

    skill_text, _ = read_text_file(root, "ship-it/SKILL.md")
    match = FRONT_VERSION_RE.search(skill_text or "")
    add("ship-it/SKILL.md", match.group(1) if match else None)

    for source in ("ship-it/CHANGELOG.md", "CHANGELOG.md"):
        text, _ = read_text_file(root, source)
        match = CHANGELOG_VERSION_RE.search(text or "")
        add(source, match.group(1) if match else None)

    if not sources:
        return failures, warnings
    expected = sources[0][1]
    # README 两处版本引用：只校验「等于当前 ship-it 版本」的引用至少两处；
    # 其他 skill 的版本（如 docs-architect 1.0.0）不是 ship-it 版本来源，不参与一致性判定。
    readme_text, _ = read_text_file(root, "README.md")
    readme_matches = [value for value in SEMVER_RE.findall(readme_text or "") if value == expected]
    if len(readme_matches) < 2:
        failures.append({"check": "version", "file": "README.md", "line": 0,
                         "reason": "README 版本引用不足两处（%s 实际 %d 处）" % (expected, len(readme_matches))})
    for source, value in sources:
        if value != expected:
            failures.append({"check": "version", "file": source, "line": 0,
                             "reason": "版本不一致：来源 = %s（期望 %s）" % (value, expected)})

    # B-109（2026-12-25）：SKILL.md **正文**里的「当前 vX.Y.Z」必须等于 frontmatter 版本。
    #
    # 为什么加：v8.2.0 只改了 frontmatter 与三处 CHANGELOG/README，正文两处「当前 v8.1.0」
    # 漏改，导致 test_c12_version_700 与 test_c1_version_consistency 恒红——而这两个测试
    # 只在 run_suite 里跑，Step 3 只跑 check_docs，发现不了。本函数是版本号的唯一检查点，
    # 却只看 frontmatter。补上正文检查后，一次调用就能同时发现两处。
    body_refs = re.findall(r"当前\s*v(\d+\.\d+\.\d+)", skill_text or "")
    stale = sorted({v for v in body_refs if v != expected})
    if stale:
        failures.append({
            "check": "version",
            "file": "ship-it/SKILL.md",
            "line": 0,
            "reason": "正文版本引用与 frontmatter 不一致：正文出现 %s（期望 %s）"
                      % ("、".join("v" + v for v in stale), expected),
        })
    return failures, warnings


def check_test_version_literals(root: Path) -> tuple[list[dict], list[str]]:
    """C3（B-122）：扫测试文件里的版本字面量断言。

    为什么加：写死版本号的测试每轮升版本都红（v8.2.2 修过 4 处，v8.3.0 又犯 1 处）。
    「记得别写死」这个原则没用，必须机器查。

    判据：assertEqual / assertIn 的第二个参数是版本号字面量（形如 "8.7.0"）。
    不判：assertRegex 用正则断言格式——那是正确写法。

    只看 tests/test_*.py，不扫其他目录。
    """
    failures: list[dict] = []
    warnings: list[str] = []
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return failures, warnings

    # 匹配 assertEqual(..., "X.Y.Z") / assertIn("X.Y.Z", ...) / assertIn(..., "X.Y.Z")
    # 但排除 assertRegex（正确写法）
    version_literal = re.compile(r"\d+\.\d+\.\d+")
    # 判据收紧：只扫「断言里出现**当前版本号**」的——历史契约断言（如 assertIn("4.5.0", ...)
    # 测 v4.5.0 的行为）不该判红，那是历史事实。
    skill_text, _ = read_text_file(root, "ship-it/SKILL.md")
    ver_match = FRONT_VERSION_RE.search(skill_text or "")
    if not ver_match:
        return failures, warnings
    current_version = ver_match.group(1)

    assert_call = re.compile(r"assert(?:Equal|In)\s*\(")

    for path in sorted(tests_dir.glob("test_*.py")):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").split(chr(10))
        except OSError:
            continue
        rel = "tests/" + path.name
        for idx, line in enumerate(lines, 1):
            # 排除「构造违规数据」的行：测试 C3 本身需要在临时文件里写一段
            # `self.assertEqual("8.7.0", ...)` 作为被扫对象，那不是真断言。
            # 判据：该行的 assertXxx( 出现在引号内部（即被字符串包裹）。
            stripped = line.lstrip()
            if stripped.startswith(("'", '"')) or "write_text(" in line:
                continue
            if not assert_call.search(line):
                continue
            # 只找「当前版本号」的字面量（历史版本号是历史事实，不该判红）
            pat = re.compile(chr(34) + r'(\d+\.\d+\.\d+)' + chr(34) + '|' + chr(39) + r'(\d+\.\d+\.\d+)' + chr(39))
            for m in pat.finditer(line):
                found = m.group(1) or m.group(2)
                if not found or found != current_version:
                    continue
                # 同一行同一版本号只报一次
                if any(f['line'] == idx and f['file'] == rel for f in failures):
                    continue
                if not found:
                    continue
                if found != current_version:
                    continue
                failures.append({
                    "check": "test_version_literal",
                    "file": rel,
                    "line": idx,
                    "reason": "测试写死当前版本号 %r——用 assertRegex 断言格式，不断言具体数字（写死会让每次升版本都红）" % found,
                })
    return failures, warnings


CHECK_FUNCS = {
    "hallucination": check_hallucination,
    "links": check_links,
    "encoding": check_encoding,
    "secrets": check_secrets,
    "eol": check_eol,
    "version": check_version,
    "test_version_literal": check_test_version_literals,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="v7.0.0 静态质量闸门（C1–C7）：六项检查，默认全跑",
    )
    parser.add_argument("--root", default=".", help="仓库根（默认当前目录）")
    parser.add_argument("--only", choices=CHECKS, default=None,
                        help="只跑一项：%s" % " / ".join(CHECKS))
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    # C1（#83）：--fix 自动把 CRLF 转 LF（.ps1 除外）。默认关闭，行为不变。
    parser.add_argument("--fix", action="store_true",
                        help="自动修复 eol 检查（CRLF → LF，.ps1 除外）")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print("ERROR: --root 不是目录：%s" % args.root)
        return 2
    root = Path(os.path.realpath(str(root)))
    selected = [args.only] if args.only else list(CHECKS)
    failures: list[dict] = []
    warnings: list[str] = []
    product = product_files(root)
    report = {
        "ok": True,
        "root": str(root),
        "only": args.only,
        "scanned_files": {
            "product": len(product),
            "markdown": len([rel for rel in product if Path(rel).suffix.lower() == MD_EXT]),
            "text": len([rel for rel in product if Path(rel).suffix.lower() in TEXT_EXTS]),
        },
        "checks": {},
    }
    for name in selected:
        # C1（#83）：只有 eol 检查接受 fix 参数
        if name == "eol" and getattr(args, "fix", False):
            check_failures, check_warnings = CHECK_FUNCS[name](root, fix=True)
        else:
            check_failures, check_warnings = CHECK_FUNCS[name](root)
        report["checks"][name] = {
            "failures": check_failures,
            "warnings": check_warnings,
            "ok": not check_failures,
        }
        failures.extend(check_failures)
        warnings.extend(check_warnings)
    report["ok"] = not failures
    report["failures"] = failures
    report["warnings"] = warnings
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    for item in failures:
        location = item["file"] if not item.get("line") else "%s:%d" % (item["file"], item["line"])
        print("%s: %s" % (location, item["reason"]))
    for warning in warnings:
        print("WARN: %s" % warning)
    print("结果: %s（%d 失败 / %d 警告；检查项：%s）" % (
        "PASS" if report["ok"] else "FAIL", len(failures), len(warnings), "、".join(selected)))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
