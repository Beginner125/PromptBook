"""命令行入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .build import build_file
from .errors import CompileError, Diagnostic


def main(argv: list[str] | None = None) -> int:
    """编译命令入口。

    Args:
        argv: 命令行参数，None 表示取 sys.argv。

    Returns:
        退出码：0 成功，1 编译错误，2 用法错误。
    """
    parser = argparse.ArgumentParser(prog="pbk", description="把 .pbk 源文件编译成干净的 .md")
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build", help="编译源文件")
    build_parser.add_argument("paths", nargs="+", type=Path, metavar="路径")
    build_parser.add_argument("-o", "--out", type=Path, default=Path("dist"), metavar="目录")
    build_parser.add_argument("--check", action="store_true", help="只编译，不写盘")
    level = build_parser.add_mutually_exclusive_group()
    level.add_argument("--strict", dest="strictness", action="store_const", const="strict", help="字数超限即报错（默认）")
    level.add_argument("--warn", dest="strictness", action="store_const", const="warn", help="字数超限只提示")
    level.add_argument("--off", dest="strictness", action="store_const", const="off", help="不检查字数")
    build_parser.set_defaults(strictness="strict")

    args = parser.parse_args(argv)
    if args.command != "build":
        return 2
    return _build(args)


def _build(args: argparse.Namespace) -> int:
    pairs = _collect(args.paths)
    if pairs is None:
        return 2

    results: list[tuple[Path, str]] = []
    diagnostics: list[Diagnostic] = []
    for source, relative in pairs:
        artifact = args.out / relative.with_suffix(".md")
        try:
            if artifact.resolve() == source.resolve():
                raise CompileError(source, 0, "产物路径与源文件相同，拒绝写入")
            result = build_file(source, strictness=args.strictness)
        except CompileError as exc:
            diagnostics.append(exc.diagnostic())
            continue
        diagnostics.extend(result.warnings)
        results.append((artifact, result.text))

    failed = any(item.is_error for item in diagnostics)
    for item in sorted(diagnostics, key=lambda d: (str(d.path), d.line)):
        stream = sys.stderr if item.is_error else sys.stdout
        print(item.format(), file=stream)
    if failed:
        return 1
    if args.check:
        return 0
    for artifact, text in results:
        if not text:
            continue
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text(text, encoding="utf-8", newline="\n")
    return 0


def _collect(paths: list[Path]) -> list[tuple[Path, Path]] | None:
    """把输入路径展开成（源文件, 相对路径）列表。"""
    pairs: list[tuple[Path, Path]] = []
    for path in paths:
        if path.is_dir():
            pairs.extend((found, found.relative_to(path)) for found in sorted(path.rglob("*.pbk")))
        elif path.is_file():
            pairs.append((path, Path(path.name)))
        else:
            print(f"{path}: 不是文件也不是目录", file=sys.stderr)
            return None
    if not pairs:
        print("没有找到 .pbk 源文件", file=sys.stderr)
        return None
    return pairs
