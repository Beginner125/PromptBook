"""展开块引用与参数。"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator, Literal

from .errors import CompileError
from .syntax import Block, Document, Line, parse

ESCAPED_OPEN = "\\{{"
OPEN = "{{"
CLOSE = "}}"
HASH = "#"

Node = tuple[Path, str]
ArgKind = Literal["literal", "block", "inline"]


class SourceLoader:
    """按需读取并缓存源文件。"""

    def __init__(self) -> None:
        self._cache: dict[Path, Document] = {}

    def load(self, path: Path) -> Document:
        """读取并解析一个源文件，同一路径只解析一次。

        Raises:
            CompileError: 文件读不到或解析失败。
        """
        key = path.resolve()
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        try:
            text = key.read_text(encoding="utf-8")
        except OSError as exc:
            raise CompileError(key, 0, f"读不到文件：{exc}") from exc
        doc = parse(text, key)
        self._cache[key] = doc
        return doc


def iter_parts(text: str, path: Path, no: int) -> Iterator[tuple[bool, str]]:
    """把文本切成普通片段与 `{{…}}` 记号。

    花括号按层配对，所以记号里可以再套 `{{…}}`。

    Yields:
        (是否普通文本, 内容)。
    """
    plain: list[str] = []
    index = 0
    size = len(text)
    while index < size:
        if text.startswith(ESCAPED_OPEN, index):
            plain.append(OPEN)
            index += len(ESCAPED_OPEN)
        elif text.startswith(OPEN, index):
            end = _match_close(text, index, path, no)
            if plain:
                yield True, "".join(plain)
                plain.clear()
            yield False, text[index + len(OPEN):end]
            index = end + len(CLOSE)
        else:
            plain.append(text[index])
            index += 1
    if plain:
        yield True, "".join(plain)


def _match_close(text: str, start: int, path: Path, no: int) -> int:
    """找出与 `start` 处 `{{` 配对的 `}}`，返回它第一个 `}` 的下标。"""
    depth = 0
    index = start
    size = len(text)
    while index < size:
        if text.startswith(ESCAPED_OPEN, index):
            index += len(ESCAPED_OPEN)
            continue
        if text.startswith(OPEN, index):
            depth += 1
            index += len(OPEN)
            continue
        if text.startswith(CLOSE, index):
            depth -= 1
            index += len(CLOSE)
            if depth == 0:
                return index - len(CLOSE)
            continue
        index += 1
    raise CompileError(path, no, "{{ 没有闭合")


def parameter_names(doc: Document, block: Block) -> set[str]:
    """收集块正文里用到的参数名，含写在调用实参里的。"""
    names: set[str] = set()
    for line in block.lines:
        _collect_params(line.text, doc.path, line.no, names)
    return names


def _collect_params(text: str, path: Path, no: int, names: set[str]) -> None:
    for is_text, body in iter_parts(text, path, no):
        if not is_text:
            _collect_body(body, path, no, names)


def _collect_body(body: str, path: Path, no: int, names: set[str]) -> None:
    """收集一个记号体里用到的参数，含实参里的嵌套调用。"""
    stripped = body.strip()
    if stripped.startswith("$"):
        if stripped[1:]:
            names.add(stripped[1:])
        return
    _, rest = _split_head(stripped)
    if not rest:
        return
    for _, value, kind in _parse_args(rest, path, no):
        if kind == "inline":
            _collect_body(value, path, no, names)


class Expander:
    """把文档展开成最终的行。

    Args:
        loader: 源文件加载器，默认新建一个。
    """

    def __init__(self, loader: SourceLoader | None = None) -> None:
        self.loader = loader or SourceLoader()
        self.sizes: dict[tuple[Path, int], tuple[Document, Block, int]] = {}

    def expand_block(self, doc: Document, block: Block) -> list[str]:
        """展开一个块，递归处理其中的引用与参数。"""
        return self._expand_lines(doc, block, {}, [(doc.path, block.name)])

    def _expand_lines(self, doc: Document, block: Block, env: dict[str, str], stack: list[Node]) -> list[str]:
        out: list[str] = []
        for line in block.lines:
            out.extend(self._expand_line(line, doc, env, stack))
        self._record(doc, block, out)
        return out

    def _record(self, doc: Document, block: Block, lines: list[str]) -> None:
        """记录一次展开的字数，同一块取最大的一次。"""
        count = sum(1 for char in "\n".join(lines) if not char.isspace())
        key = (doc.path, block.line_no)
        kept = self.sizes.get(key)
        if kept is None or count > kept[2]:
            self.sizes[key] = (doc, block, count)

    def _expand_line(self, line: Line, doc: Document, env: dict[str, str], stack: list[Node]) -> list[str]:
        out = [""]
        for is_text, body in iter_parts(line.text, doc.path, line.no):
            _emit(out, body if is_text else self._resolve(body, doc, env, stack, line.no))
        return out

    def _resolve(self, body: str, doc: Document, env: dict[str, str], stack: list[Node], no: int) -> str:
        if body != body.strip():
            raise CompileError(doc.path, no, "{{ 与 }} 内不能有空格")
        if body.startswith("$"):
            return self._resolve_param(body, doc, env, no)

        head, rest = _split_head(body)
        if rest:
            return self._resolve_call(head, rest, doc, env, stack, no)
        target_doc, block = self._lookup(doc, head, no)
        if parameter_names(target_doc, block):
            raise CompileError(doc.path, no, f"块带参数，必须调用而不是直接引用：{head}")
        return "\n".join(self._expand_lines(target_doc, block, {}, self._enter(target_doc, block, stack, doc, no)))

    def _resolve_param(self, body: str, doc: Document, env: dict[str, str], no: int) -> str:
        name = body[1:]
        if not name or any(ch.isspace() for ch in name):
            raise CompileError(doc.path, no, f"参数写法不对：{body}")
        if name not in env:
            raise CompileError(doc.path, no, f"参数没有给值：${name}")
        return env[name]

    def _resolve_call(
        self,
        head: str,
        rest: str,
        doc: Document,
        env: dict[str, str],
        stack: list[Node],
        no: int,
    ) -> str:
        args = _parse_args(rest, doc.path, no)
        keys = [key for key, _, _ in args]
        if len(keys) != len(set(keys)):
            raise CompileError(doc.path, no, f"同一次调用里参数重复：{head}")
        target_doc, block = self._lookup(doc, head, no)
        values: dict[str, str] = {}
        for key, value, kind in args:
            if kind == "literal":
                values[key] = value
                continue
            if kind == "inline":
                values[key] = self._resolve(value, doc, env, stack, no)
                continue
            try:
                arg_doc, arg_block = self._lookup(doc, value, no)
            except CompileError as exc:
                hint = f"参数 {key} 找不到块 {value}；要传字面量请加引号：{key}=\"{value}\""
                raise CompileError(doc.path, no, hint) from exc
            if parameter_names(arg_doc, arg_block):
                raise CompileError(doc.path, no, f"参数值不能用带参数的块：{value}")
            arg_stack = self._enter(arg_doc, arg_block, stack, doc, no)
            values[key] = "\n".join(self._expand_lines(arg_doc, arg_block, {}, arg_stack))
        required = parameter_names(target_doc, block)
        if set(values) != required:
            raise CompileError(doc.path, no, f"调用 {head} 的参数不对：{_diff(required, set(values))}")
        call_stack = self._enter(target_doc, block, stack, doc, no)
        return "\n".join(self._expand_lines(target_doc, block, values, call_stack))

    def _lookup(self, doc: Document, head: str, no: int) -> tuple[Document, Block]:
        if HASH in head:
            raw_path, _, name = head.partition(HASH)
            target_doc = self.loader.load(doc.path.parent / f"{raw_path}.pbk")
        else:
            target_doc, name = doc, head
        block = target_doc.block(name)
        if block is None:
            raise CompileError(doc.path, no, f"找不到块：{head}")
        return target_doc, block

    def _enter(
        self,
        doc: Document,
        block: Block,
        stack: list[Node],
        origin_doc: Document,
        no: int,
    ) -> list[Node]:
        node = (doc.path, block.name)
        if node in stack:
            start = stack.index(node)
            chain = " → ".join(f"{path.name}#{name}" for path, name in stack[start:] + [node])
            raise CompileError(origin_doc.path, no, f"引用成环：{chain}")
        return stack + [node]


def _emit(out: list[str], text: str) -> None:
    """把一段可能多行的文本并入正在拼的行列表。"""
    if not text:
        return
    parts = text.split("\n")
    out[-1] += parts[0]
    out.extend(parts[1:])


def _split_head(body: str) -> tuple[str, str]:
    """把记号切成（头, 其余）；没有其余时第二项为空串。"""
    cut = _first_space(body)
    if cut < 0:
        return body, ""
    return body[:cut], body[cut:].strip()


def _first_space(text: str) -> int:
    for index, char in enumerate(text):
        if char.isspace():
            return index
    return -1


def _diff(required: set[str], given: set[str]) -> str:
    missing = sorted(required - given)
    extra = sorted(given - required)
    parts: list[str] = []
    if missing:
        parts.append(f"缺少 {', '.join(missing)}")
    if extra:
        parts.append(f"多余 {', '.join(extra)}")
    return "；".join(parts)


def _parse_args(text: str, path: Path, no: int) -> list[tuple[str, str, ArgKind]]:
    """解析模板实参。

    Returns:
        (参数名, 值, 值类型)；值类型是 `literal`、`block` 或 `inline`。
    """
    args: list[tuple[str, str, ArgKind]] = []
    index = 0
    size = len(text)
    while True:
        while index < size and text[index].isspace():
            index += 1
        if index >= size:
            return args
        equals = text.find("=", index)
        if equals < 0:
            raise CompileError(path, no, f"参数缺少 =：{text[index:]}")
        key = text[index:equals].strip()
        if not key or any(ch.isspace() for ch in key):
            raise CompileError(path, no, f"参数名不合法：{text[index:equals]!r}")
        index = equals + 1
        if index < size and text[index] == '"':
            value, index = _read_literal(text, index + 1, key, path, no)
            args.append((key, value, "literal"))
        elif text.startswith(OPEN, index):
            end = _match_close(text, index, path, no)
            args.append((key, text[index + len(OPEN):end], "inline"))
            index = end + len(CLOSE)
        else:
            start_index = index
            while index < size and not text[index].isspace():
                index += 1
            if start_index == index:
                raise CompileError(path, no, f"参数缺少值：{key}")
            args.append((key, text[start_index:index], "block"))


def _read_literal(text: str, index: int, key: str, path: Path, no: int) -> tuple[str, int]:
    """读一个引号字符串，支持 `\\"`。"""
    value: list[str] = []
    size = len(text)
    while True:
        if index >= size:
            raise CompileError(path, no, f"参数的引号没有闭合：{key}")
        char = text[index]
        if char == "\\" and index + 1 < size and text[index + 1] == '"':
            value.append('"')
            index += 2
            continue
        if char == '"':
            return "".join(value), index + 1
        value.append(char)
        index += 1
