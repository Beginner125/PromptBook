#!/usr/bin/env python3
"""检查中文文档的改动是否同步到对应的英文文档。

中文文档是信息源，英文必须在同一个提交里跟上。CI 和本地提交前都可以跑：

    python3 scripts/check_docs_sync.py --base origin/main
"""

from __future__ import annotations

import argparse
import subprocess
import sys

MAPPING = {
    "docs/00_文档导航.md": "docs-en/00_index.md",
    "docs/01_语言规范.md": "docs-en/01_language-spec.md",
    "docs/02_编译器实现.md": "docs-en/02_compiler.md",
    "editors/README.zh-CN.md": "editors/README.md",
}


def missing_translations(changed: list[str]) -> list[str]:
    """返回改了中文却没有同步英文的源文件。"""
    touched = set(changed)
    return [source for source, target in MAPPING.items() if source in touched and target not in touched]


def unmapped(changed: list[str]) -> list[str]:
    """返回新加进 docs/ 但没登记英文对照的文件。"""
    return [path for path in changed if path.startswith("docs/") and path not in MAPPING]


def _diff(names: list[str]) -> list[str] | None:
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", "diff", "--name-only", "--diff-filter=ACMR", *names],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line]


def _untracked() -> list[str]:
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line]


def changed_paths(base: str) -> list[str] | None:
    """列出 base 到工作区之间改动的文件，基准不可用时返回 None。

    同时算上还没提交的改动，所以本地提交前就能跑。
    """
    committed = _diff([f"{base}...HEAD"])
    if committed is None:
        return None
    pending = _diff(["HEAD"]) or []
    return sorted(set(committed) | set(pending) | set(_untracked()))


def main(argv: list[str] | None = None) -> int:
    """执行检查，返回进程退出码。"""
    parser = argparse.ArgumentParser(description="检查 docs/ 与 docs-en/ 是否同步")
    parser.add_argument("--base", default="origin/main", help="对比的基准，默认 origin/main")
    args = parser.parse_args(argv)

    paths = changed_paths(args.base)
    if paths is None:
        print(f"跳过检查：无法对比 {args.base}", file=sys.stderr)
        return 0

    problems = 0
    for source in missing_translations(paths):
        print(f"{source} 改了，但 {MAPPING[source]} 没有同步", file=sys.stderr)
        problems += 1
    for path in unmapped(paths):
        print(f"{path} 没有英文对照，请在 MAPPING 里补一行", file=sys.stderr)
        problems += 1
    if problems:
        print("docs/ 与 docs-en/ 必须在同一个提交里一起改。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
