"""编译器的端到端用例。"""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from promptbook.build import build_file
from promptbook.cli import main
from promptbook.errors import CompileError

CASES = Path(__file__).parent / "cases"


class GoldenTest(unittest.TestCase):
    """逐用例比对编译产物与期望文件。"""

    def test_cases(self) -> None:
        for case in sorted(path for path in CASES.iterdir() if path.is_dir()):
            with self.subTest(case=case.name):
                result = build_file(case / "input.pbk")
                expected = (case / "expected.md").read_text(encoding="utf-8")
                self.assertEqual(result.text, expected)


class ErrorTest(unittest.TestCase):
    """覆盖各种报错路径。"""

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def _error(self, text: str) -> str:
        path = self._write("case.pbk", text)
        with self.assertRaises(CompileError) as ctx:
            build_file(path)
        return str(ctx.exception)

    def test_unclosed_block(self) -> None:
        self.assertIn("块没有结束", self._error("::: 块\n内容\n"))

    def test_unexpected_close(self) -> None:
        self.assertIn("多余的块结束标记", self._error(":::\n"))

    def test_nested_block(self) -> None:
        self.assertIn("块不能嵌套", self._error("::: A\n::: B\n:::\n:::\n"))

    def test_duplicate_name(self) -> None:
        self.assertIn("块名重复", self._error("::: A\n:::\n::: A\n:::\n"))

    def test_content_outside_block(self) -> None:
        self.assertIn("块外不能有内容", self._error("裸露的正文\n"))

    def test_unclosed_comment(self) -> None:
        self.assertIn("注释没有闭合", self._error("<!-- 没关\n正文\n"))

    def test_multiline_comment_with_text(self) -> None:
        self.assertIn("必须独占整行", self._error("::: MAIN\n正文 <!-- 开始\n结束 -->\n:::\n"))

    def test_missing_block(self) -> None:
        self.assertIn("找不到块", self._error("::: MAIN\n{{没有}}\n:::\n"))

    def test_cycle(self) -> None:
        text = "::: MAIN\n{{A}}\n:::\n\n::: A\n{{B}}\n:::\n\n::: B\n{{A}}\n:::\n"
        self.assertIn("引用成环", self._error(text))

    def test_main_with_params(self) -> None:
        self.assertIn("MAIN 不能带参数", self._error("::: MAIN\n{{$x}}\n:::\n"))

    def test_template_without_args(self) -> None:
        self.assertIn("必须调用", self._error("::: MAIN\n{{T}}\n:::\n\n::: T\n{{$x}}\n:::\n"))

    def test_missing_arg(self) -> None:
        text = '::: MAIN\n{{T y="1"}}\n:::\n\n::: T\n{{$x}}\n:::\n'
        self.assertIn("缺少", self._error(text))

    def test_extra_arg(self) -> None:
        text = '::: MAIN\n{{T x="1" y="2"}}\n:::\n\n::: T\n{{$x}}\n:::\n'
        self.assertIn("多余", self._error(text))

    def test_limit_strict(self) -> None:
        text = "::: MAIN\n{{块}}\n:::\n\n::: 块 [2]\n四个字符\n:::\n"
        self.assertIn("超出字数上限", self._error(text))

    def test_limit_warn(self) -> None:
        path = self._write("case.pbk", "::: MAIN\n{{块}}\n:::\n\n::: 块 [2]\n四个字符\n:::\n")
        result = build_file(path, strictness="warn")
        self.assertEqual(len(result.warnings), 1)
        self.assertFalse(result.warnings[0].is_error)

    def test_limit_off(self) -> None:
        path = self._write("case.pbk", "::: MAIN\n{{块}}\n:::\n\n::: 块 [2]\n四个字符\n:::\n")
        result = build_file(path, strictness="off")
        self.assertEqual(result.warnings, ())


class BehaviorTest(unittest.TestCase):
    """没有报错但值得固定下来的行为。"""

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _build(self, text: str) -> str:
        path = self.root / "case.pbk"
        path.write_text(text, encoding="utf-8")
        return build_file(path).text

    def test_without_main_produces_nothing(self) -> None:
        self.assertEqual(self._build("::: 公共\n内容\n:::\n"), "")

    def test_main_only_emits_itself(self) -> None:
        text = "::: MAIN\n正文\n:::\n\n::: 别的\n不出现\n:::\n"
        self.assertEqual(self._build(text), "正文\n")

    def test_block_used_twice_is_not_a_cycle(self) -> None:
        text = "::: MAIN\n{{A}}-{{A}}\n:::\n\n::: A\nx\n:::\n"
        self.assertEqual(self._build(text), "x-x\n")

    def test_artifact_has_no_leading_blank_lines(self) -> None:
        self.assertEqual(self._build("::: MAIN\n\n正文\n\n:::\n"), "正文\n")

    def test_inline_call_as_argument(self) -> None:
        text = (
            '::: MAIN\n{{外壳 a={{内层 x="v"}}}}\n:::\n\n'
            "::: 外壳\n[{{$a}}]\n:::\n\n"
            "::: 内层\n<{{$x}}>\n:::\n"
        )
        self.assertEqual(self._build(text), "[<v>]\n")

    def test_param_forwarding(self) -> None:
        text = (
            '::: MAIN\n{{外层 n="v"}}\n:::\n\n'
            "::: 外层\n{{内层 m={{$n}}}}\n:::\n\n"
            "::: 内层\n[{{$m}}]\n:::\n"
        )
        self.assertEqual(self._build(text), "[v]\n")

    def test_deep_nesting(self) -> None:
        text = (
            '::: MAIN\n{{A v={{B w={{C z="x"}}}}}}\n:::\n\n'
            "::: A\n1{{$v}}\n:::\n\n"
            "::: B\n2{{$w}}\n:::\n\n"
            "::: C\n3{{$z}}\n:::\n"
        )
        self.assertEqual(self._build(text), "123x\n")


class CliTest(unittest.TestCase):
    """命令行行为。"""

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_build_writes_artifacts(self) -> None:
        source = self.root / "src"
        source.mkdir()
        (source / "a.pbk").write_text("::: MAIN\n内容\n:::\n", encoding="utf-8")
        out = self.root / "dist"
        self.assertEqual(main(["build", str(source), "-o", str(out)]), 0)
        self.assertEqual((out / "a.md").read_text(encoding="utf-8"), "内容\n")

    def test_library_file_writes_nothing(self) -> None:
        source = self.root / "src"
        source.mkdir()
        (source / "lib.pbk").write_text("::: 公共\n内容\n:::\n", encoding="utf-8")
        out = self.root / "dist"
        self.assertEqual(main(["build", str(source), "-o", str(out)]), 0)
        self.assertFalse(out.exists())

    def test_failure_writes_nothing(self) -> None:
        source = self.root / "src"
        source.mkdir()
        (source / "ok.pbk").write_text("::: MAIN\nfine\n:::\n", encoding="utf-8")
        (source / "bad.pbk").write_text("::: MAIN\n{{没有}}\n:::\n", encoding="utf-8")
        out = self.root / "dist"
        self.assertEqual(main(["build", str(source), "-o", str(out)]), 1)
        self.assertFalse(out.exists())

    def test_check_writes_nothing(self) -> None:
        source = self.root / "src"
        source.mkdir()
        (source / "a.pbk").write_text("::: MAIN\n内容\n:::\n", encoding="utf-8")
        out = self.root / "dist"
        self.assertEqual(main(["build", str(source), "-o", str(out), "--check"]), 0)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
