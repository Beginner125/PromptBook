"""编译期错误与诊断。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Diagnostic:
    """一条编译诊断。

    Attributes:
        path: 出错文件。
        line: 1 起的行号，0 表示整文件级问题。
        message: 说明。
        is_error: True 为错误，False 为警告。
    """

    path: Path
    line: int
    message: str
    is_error: bool = True

    def format(self) -> str:
        """拼成 `路径:行: 说明`。"""
        return f"{self.path}:{self.line}: {self.message}"


class CompileError(Exception):
    """编译期错误，带文件与行号。

    Args:
        path: 出错文件。
        line: 1 起的行号，0 表示整文件级问题。
        message: 说明。
    """

    def __init__(self, path: Path, line: int, message: str) -> None:
        super().__init__(f"{path}:{line}: {message}")
        self.path = path
        self.line = line
        self.message = message

    def diagnostic(self) -> Diagnostic:
        """转成可打印的诊断。"""
        return Diagnostic(self.path, self.line, self.message)
