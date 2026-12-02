"""解析 `.pbk` 源文件：切块、剥注释、还原行首转义。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .errors import CompileError

STRUCT_PREFIX = ":::"
COMMENT_OPEN = "<!--"
COMMENT_CLOSE = "-->"
_HEAD_RE = re.compile(r"([^\s\[\]#$]+)(?:\s*\[(\d+)\])?")


@dataclass(frozen=True)
class Line:
    """一行正文，保留源文件行号。"""

    text: str
    no: int


@dataclass
class Block:
    """一个具名块。

    Attributes:
        name: 块名。
        limit: 字数上限，None 表示不限。
        line_no: 结构行所在行号。
        lines: 正文行。
    """

    name: str
    limit: int | None
    line_no: int
    lines: list[Line] = field(default_factory=list)


@dataclass
class Document:
    """一份源文件的解析结果。

    Attributes:
        path: 源文件路径。
        blocks: 按出现顺序排列的块。
    """

    path: Path
    blocks: list[Block] = field(default_factory=list)

    def block(self, name: str) -> Block | None:
        """按名字取块，找不到返回 None。"""
        for block in self.blocks:
            if block.name == name:
                return block
        return None


def parse(text: str, path: Path) -> Document:
    """解析源文本。

    Args:
        text: 源文件全文。
        path: 源文件路径，用于报错定位。

    Returns:
        解析出的文档模型。

    Raises:
        CompileError: 结构行不合法、块未闭合或重名、注释未闭合、跨行注释与正文同行。
    """
    doc = Document(path=path)
    current: Block | None = None
    in_comment = False
    comment_line = 0

    for no, raw in enumerate(_split_lines(text), start=1):
        if in_comment:
            in_comment, closed = _close_comment(raw, path, no)
            if closed:
                comment_line = 0
            continue
        if raw.startswith(STRUCT_PREFIX):
            head = _parse_head(raw, path, no)
            if head is None:
                if current is None:
                    raise CompileError(path, no, "多余的块结束标记")
                doc.blocks.append(current)
                current = None
            else:
                if current is not None:
                    raise CompileError(path, no, "块不能嵌套，先结束上一个块")
                name, limit = head
                if doc.block(name) is not None:
                    raise CompileError(path, no, f"块名重复：{name}")
                current = Block(name=name, limit=limit, line_no=no)
            continue

        body = _unescape_prefix(raw)
        cleaned, opening = _strip_comments(body, path, no)
        if opening:
            in_comment = True
            comment_line = no
        if cleaned is None:
            continue
        if current is None:
            if cleaned.strip():
                raise CompileError(path, no, "块外不能有内容，请写进块里")
            continue
        current.lines.append(Line(text=cleaned, no=no))

    if in_comment:
        raise CompileError(path, comment_line or 1, "注释没有闭合")
    if current is not None:
        raise CompileError(path, current.line_no, f"块没有结束：{current.name}")
    return doc


def _split_lines(text: str) -> list[str]:
    """统一换行与 BOM，切成行列表。"""
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _unescape_prefix(raw: str) -> str:
    """去掉行首为转义 `:::` 而加的那一格空格。"""
    if raw.startswith(" ") and raw[1:].startswith(STRUCT_PREFIX):
        return raw[1:]
    return raw


def _strip_comments(raw: str, path: Path, no: int) -> tuple[str | None, bool]:
    """剥掉行内注释。

    Returns:
        (保留的文本，None 表示整行删除；是否开启了未闭合的多行注释)
    """
    had_comment = COMMENT_OPEN in raw
    out: list[str] = []
    index = 0
    while True:
        start = raw.find(COMMENT_OPEN, index)
        if start < 0:
            out.append(raw[index:])
            break
        end = raw.find(COMMENT_CLOSE, start + len(COMMENT_OPEN))
        if end < 0:
            if raw[:start].strip():
                raise CompileError(path, no, "跨行注释必须独占整行，不能与正文同行")
            return None, True
        out.append(raw[index:start])
        index = end + len(COMMENT_CLOSE)
    cleaned = "".join(out)
    if had_comment:
        cleaned = cleaned.rstrip()
    if had_comment and not cleaned.strip():
        return None, False
    return cleaned, False


def _close_comment(raw: str, path: Path, no: int) -> tuple[bool, bool]:
    """处理多行注释里的一行。

    Returns:
        (是否仍在注释中, 是否在这一行闭合)
    """
    end = raw.find(COMMENT_CLOSE)
    if end < 0:
        return True, False
    if raw[end + len(COMMENT_CLOSE):].strip():
        raise CompileError(path, no, "跨行注释的结束标记后不能再有正文")
    return False, True


def _parse_head(raw: str, path: Path, no: int) -> tuple[str, int | None] | None:
    """解析结构行。

    Returns:
        (块名, 上限)，None 表示这是块结束标记。
    """
    cleaned, opening = _strip_comments(raw, path, no)
    if opening or cleaned is None:
        raise CompileError(path, no, "结构行不能开启多行注释")
    rest = cleaned[len(STRUCT_PREFIX):]
    if not rest.strip():
        return None
    if not rest[0].isspace():
        raise CompileError(path, no, "结构行的 ::: 之后必须有空格")
    head = rest.strip()
    match = _HEAD_RE.fullmatch(head)
    if match is None:
        raise CompileError(path, no, f"无法解析的块头：{head}")
    limit = int(match.group(2)) if match.group(2) is not None else None
    return match.group(1), limit
