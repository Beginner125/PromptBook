# STYLES.md

**代码编写规范**

---

## 1. 风格与格式

- 格式化与 lint 交给 `ruff` 等自动工具，不在评审里争论风格。
- 行宽 **120**。
- 函数体用空行切成有语义的块，块内不空行。
- 注释用中文，只描述当前状态，不写变更史。

---

## 2. 类型注解

### 严格程度

- 公共接口（类公开方法、模块导出函数、跨包协议）必须完整标注；内部实现允许宽松。
- 类型是辅助手段，优先保证运行时性能，不为凑类型引入额外变量或一行包装函数。
- 预期有某属性的对象就用 `obj.attr`；不要用 `getattr(obj, "attr", None)` 把契约问题推到下游。

### 取舍

- 先尝试精确注解、`Protocol`、`overload`、`isinstance` 收窄；`cast` 只用于运行时契约已知的收窄，不加冗余 cast。
- 只读参数用 `Mapping` / `Sequence`，不用 `MutableMapping` / `list`。
- 类型变量用后缀 `T`：`RowT = TypeVar("RowT")`。
- 文件首行启用延迟注解，避免前向引用加引号：

```python
from __future__ import annotations

class Node:
    def attach(self, child: Node) -> None: ...
```

### 抑制

- 只在行级、指定规则：`# pyright: ignore[reportGeneralTypeIssues]` 或 `# type: ignore[arg-type]`。
- 长期存在的抑制在下一行写一句原因。
- 不改全局检查配置、不放宽 `strict`、不做文件级批量忽略。

---

## 3. 文档字符串

公共模块、类、函数使用 **Google 风格**；私有函数（`_` 开头）可省略。模块级 docstring（含 `__init__.py`）必写。

- 首行一句话说明做什么，句号结尾；需要时空一行写补充说明。
- 小节顺序：`Args:`、`Keyword Args:`、`Returns:` / `Yields:`、`Raises:`、`Examples:`，小节间空一行。
- 参数不写类型与默认值（从签名读取）；长说明换行后缩进 4 空格。
- 自定义异常**必须**写进 `Raises:`；标准异常只在触发条件不明显时写。

```python
def fetch_rows(dsn: str, *, timeout: float = 30.0, limit: int | None = None) -> list[Row]:
    """从数据源读取行数据。

    Args:
        dsn: 数据库连接串。

    Keyword Args:
        timeout: 请求超时秒数。
        limit: 最大返回行数，None 表示不限制。

    Returns:
        查询结果列表，可能为空。

    Raises:
        QueryTimeoutError: 超出 timeout 未返回结果。

    Examples:

        .. code-block:: python

            rows = fetch_rows("postgres://localhost/app", limit=100)
    """
```

---

## 4. 函数签名

- 位置参数只用于 2~3 个必然同时出现的参数；可选参数一律放在 `*` 之后。
- 参数尽量不超过5个，过多时用参数对象聚合。
- 枚举类参数同时接受字符串，避免调用方额外 import：

```python
def create_agent(
    name: str,
    *,
    mode: Literal["auto", "required", "none"] | Mode = "auto",
) -> Agent:
    if isinstance(mode, str):
        mode = Mode(mode)
```

- `**kwargs` 只作逃生通道：已知参数写成显式参数；确需灵活载荷时用具名容器（`client_kwargs`、`additional_properties`），并在 docstring 说明用途与来源。
- 参数命名不遮蔽内置名。

---

## 5. 异常

- **编程错误用内置异常，领域失败用自定义异常**：参数非法用 `ValueError` / `TypeError`，状态不对用 `RuntimeError`，不为参数校验发明新异常类。
- 自定义异常继承同一根异常，按子系统分一级分支，同级叶子保持平行命名（`InvalidAuth` / `InvalidRequest` / `InvalidResponse`）。
- 一级分支用 `...Exception` 后缀，叶子类后缀在分支内保持一致。
- 重抛时保留因果链（`raise ... from exc`）；异常消息带定位信息，不带密钥；不保留重命名后的旧别名。

---

## 6. 异步

- I/O 路径默认 `async def`；同步函数只用于纯计算或阻塞工具封装。函数签名是是否 `await` 的唯一判据。
- 不在异步函数内直接做阻塞 I/O；必须时用 `asyncio.to_thread` 并注明原因。
- 并发任务必须有边界与取消语义（`TaskGroup` 或显式 `gather` + 异常处理），不留未 await 的协程。
- 协程间不共享可变状态；资源用 `async with` / `with` 释放。
