#!/bin/sh
# 从源码构建 .skill 打包文件（每个含 SKILL.md 的目录各一个，输出到 dist/）
# 用法: ./build.sh [skill-name]
set -eu
REPO="$(cd "$(dirname "$0")" && pwd)"
DIST="$REPO/dist"
mkdir -p "$DIST"

PY_CANDIDATE="$HOME/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe"
if [ -x "$PY_CANDIDATE" ]; then PY="$PY_CANDIDATE"; else PY="python"; fi

PACKAGER="$HOME/.agents/skills/skill-creator"
if [ ! -d "$PACKAGER" ]; then
    echo "未找到 skill-creator（打包器来源）。请先安装 skill-creator，或手动 zip 各 skill 目录。" >&2
    exit 1
fi

FOUND=0
for d in "$REPO"/*/; do
    [ -f "$d/SKILL.md" ] || continue
    name="$(basename "$d")"
    if [ "$#" -ge 1 ] && [ "$1" != "$name" ]; then continue; fi
    FOUND=1
    echo "打包 $name ..."
    ( cd "$PACKAGER" && "$PY" -m scripts.package_skill "${d%/}" "$DIST" )
done
if [ "$FOUND" -eq 0 ]; then
    echo "未找到可打包的 skill 目录（含 SKILL.md）。" >&2
    exit 1
fi

echo "Done:"
ls -la "$DIST"/*.skill 2>/dev/null | awk '{print "  " $9 " (" $5 " bytes)"}'
