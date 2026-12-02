"""编译：从 MAIN 块展开出产物。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import CompileError, Diagnostic
from .expand import Expander, SourceLoader, parameter_names
from .syntax import Block, Document

STRICTNESS_LEVELS = ("strict", "warn", "off")
MAIN_BLOCK = "MAIN"


@dataclass(frozen=True)
class BuildResult:
    """一次编译的结果。

    Attributes:
        text: 产物全文，空串表示这个文件不产出。
        warnings: 未阻断编译的诊断。
    """

    text: str
    warnings: tuple[Diagnostic, ...]


def build_file(source: Path, *, strictness: str = "strict", loader: SourceLoader | None = None) -> BuildResult:
    """编译一个源文件，产物是 MAIN 块的展开结果。

    Args:
        source: 源文件路径。
        strictness: 字数超限的处理方式，`strict` 报错、`warn` 提示、`off` 忽略。
        loader: 源文件加载器，默认新建。

    Returns:
        产物文本与警告；没有 MAIN 块时产物为空。

    Raises:
        CompileError: 语法、引用、参数或字数（strict 下）出错。
        ValueError: strictness 取值不认识。
    """
    if strictness not in STRICTNESS_LEVELS:
        raise ValueError(f"未知的严格等级：{strictness}")
    expander = Expander(loader)
    doc = expander.loader.load(source)
    main = doc.block(MAIN_BLOCK)
    if main is None:
        return BuildResult(text="", warnings=())
    if parameter_names(doc, main):
        raise CompileError(doc.path, main.line_no, "MAIN 不能带参数")

    lines = expander.expand_block(doc, main)
    warnings = _check_limits(expander.sizes, strictness)
    text = "\n".join(lines).strip("\n")
    if text.strip():
        text += "\n"
    else:
        text = ""
    return BuildResult(text=text, warnings=tuple(warnings))


def _check_limits(
    sizes: dict[tuple[Path, int], tuple[Document, Block, int]],
    strictness: str,
) -> list[Diagnostic]:
    """检查各块展开后的字数，同一块重复展开只报一次。"""
    if strictness == "off":
        return []
    warnings: list[Diagnostic] = []
    for doc, block, count in sizes.values():
        if block.limit is None or count <= block.limit:
            continue
        message = f"块「{block.name}」超出字数上限：{count} > {block.limit}"
        if strictness == "warn":
            warnings.append(Diagnostic(doc.path, block.line_no, message, is_error=False))
            continue
        raise CompileError(doc.path, block.line_no, message)
    return warnings
