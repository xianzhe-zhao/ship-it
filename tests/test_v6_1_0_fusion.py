"""v6.1.0 C8/C9：看板融合与交付物导航契约用例。"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
NODE = shutil.which("node") or "node"
BOARD_JSON = ROOT / "docs" / "board" / "board.json"
GEN = ROOT / "ship-it" / "board" / "gen-board.mjs"
CSS = ROOT / "ship-it" / "board" / "board.css"
LOCK = ROOT / "ship-it" / "board" / "design.lock.json"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK_BOARD = load_module("check_board_v610_fusion", ROOT / "ship-it" / "board" / "check_board.py")


def gen_board(board_json: Path, out_dir: Path):
    return subprocess.run(
        [NODE, str(GEN), str(board_json), "--out", str(out_dir)],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


DOCS_BOARD_AVAILABLE = BOARD_JSON.is_file()


@unittest.skipUnless(DOCS_BOARD_AVAILABLE, "发布仓无 docs/board，跳过看板融合用例（v7.0.0 C11）")
class C8BoardFusion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="ship-it-fusion-")
        cls.out = Path(cls._tmp.name)
        proc = gen_board(BOARD_JSON, cls.out)
        assert proc.returncode == 0, proc.stderr
        cls.html = (cls.out / "BOARD.html").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_c8_board_fusion(self):
        """C8：任务树 9 环、四段进度、定时摘要、讨论列。"""
        self.assertIn('id="panel-tree"', self.html)
        self.assertEqual(self.html.count('class="tree-node"'), 9, "C8：任务树应有 9 环")
        self.assertIn("权重 1", self.html)
        self.assertIn("segbar", self.html)
        for cls in ("seg-done", "seg-active", "seg-pending", "seg-blocked"):
            self.assertIn(cls, self.html, "C8：缺分段 %s" % cls)
        widths = [int(x) for x in re.findall(r'class="seg seg-[a-z]+" style="width:(\d+)%"', self.html)]
        self.assertEqual(len(widths), 4)
        self.assertLessEqual(abs(sum(widths) - 100), 1, "C8：四段宽度之和应约等于 100%%（实际 %r）" % widths)
        self.assertIn("定时摘要", self.html)
        self.assertIn("最近 15m", self.html)
        self.assertIn("最近 1h", self.html)
        self.assertIn("讨论", self.html)

    def test_c8_css_lock_unchanged(self):
        """C8 不变式：board.css 与设计锁一致（不改 hub 快照）。"""
        raw = CSS.read_text(encoding="utf-8")
        norm = CHECK_BOARD.normalize_css_text(raw)
        sha = hashlib.sha256(norm.encode("utf-8")).hexdigest()
        lock = json.loads(LOCK.read_text(encoding="utf-8"))
        self.assertEqual(sha, lock["board_css_sha256"], "C8：board.css 不应改动")

    def test_c8_no_inline_pixels(self):
        """C8：模板内联样式只用百分比/变量（不写死 px/颜色）。"""
        bad = [s for s in re.findall(r'style="([^"]*)"', self.html) if re.search(r"#[0-9a-fA-F]{3,8}\b|\d+px", s)]
        self.assertEqual(bad, [], "C8：内联样式出现写死 px/颜色：%r" % bad[:2])


@unittest.skipUnless(DOCS_BOARD_AVAILABLE, "发布仓无 docs/board，跳过看板导航用例（v7.0.0 C11）")
class C9EvidenceNav(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="ship-it-nav-")
        cls.out = Path(cls._tmp.name)
        proc = gen_board(BOARD_JSON, cls.out)
        assert proc.returncode == 0, proc.stderr
        cls.html = (cls.out / "BOARD.html").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _first_ws_spec(self, board: dict) -> str:
        """C9（v8.2.0）：schema 3 的 board.json 顶层没有 meta.spec，改读 workspaces[] 第一项。
        legacy 形状（schema 2）仍读 meta.spec。"""
        if isinstance(board.get("workspaces"), list) and board["workspaces"]:
            return str((board["workspaces"][0] or {}).get("spec") or "")
        return str((board.get("meta") or {}).get("spec") or "")

    def test_c9_board_evidence_nav(self):
        """C9：交付物区可点击，契约/分析页/前端演示入口存在（按看板当前契约派生，不写死某一轮路径）。"""
        board = json.loads(BOARD_JSON.read_text(encoding="utf-8"))
        spec = self._first_ws_spec(board)
        self.assertTrue(spec, "C9：看板应能定位到某个 spec 路径")
        self.assertIn("交付物", self.html)
        self.assertIn(spec, self.html, "C9：契约链接必须指向看板当前 spec")
        self.assertRegex(self.html, r"docs/reviews/[^\s\"<>]+\.html", "C9：分析页链接必须存在")
        self.assertIn("前端演示", self.html, "C9：前端演示入口必须存在（无 UI 变更时显示未声明）")
        hrefs = re.findall(r'href="([^"]+)"', self.html)
        self.assertTrue(hrefs, "C9：应有可点击链接")
        self.assertTrue(any(h.startswith("..") or h.startswith("./") for h in hrefs), "C9：链接应为相对路径")
        self.assertIn('class="path"', self.html, "C9：决策依据应为链接")

    def test_c9_missing_target_shows_missing(self):
        """C9：目标缺失显示「缺失」且不生成死链。"""
        tmp = tempfile.TemporaryDirectory(prefix="ship-it-nav-missing-")
        self.addCleanup(tmp.cleanup)
        board = json.loads(BOARD_JSON.read_text(encoding="utf-8"))
        # C9（v8.2.0）：schema 3 下 spec 在 workspaces[] 每项里；legacy 形状在 meta.spec
        if isinstance(board.get("workspaces"), list) and board["workspaces"]:
            board["workspaces"][0]["spec"] = "docs/specs/does-not-exist.md"
        else:
            board["meta"]["spec"] = "docs/specs/does-not-exist.md"
        board_path = Path(tmp.name) / "board.json"
        board_path.write_text(json.dumps(board, ensure_ascii=False), encoding="utf-8")
        out = Path(tmp.name) / "out"
        out.mkdir()
        proc = gen_board(board_path, out)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        html = (out / "BOARD.html").read_text(encoding="utf-8")
        self.assertIn("缺失", html)
        self.assertNotIn('href="docs/specs/does-not-exist.md"', html)


if __name__ == "__main__":
    unittest.main()
