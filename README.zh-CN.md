# PromptBook

**简体中文** | [English](README.md)

## 这个项目是什么？

这个项目源于我发现的一个问题和一个 idea：

1. 现在大模型能够生成提示词，但只是勉强可用，需要调整。
2. 个人写的提示词，很多时候复用不了，并且结构散乱。

于是我参照软件开发的模式做了一个 DSL，这样大家就能愉快地像写代码那样写提示词，然后 vibe coding 啦！^_^

后续计划：完善这门 DSL，配套好相关套件，比如语法高亮、自动补全、LLM 辅助生成之类的。

![编辑器里的 .pbk 源码与语法高亮](assets/demo.png)

## 现状概述

可以通过编译器，把提示词拆成可复用、可校验的源文件，编译出模型真正读到的干净文本。

- **源** `.pbk`：能写注释、分块、引用别的块、限制字数；
- **产物** `.md`：只有模型该看的内容，注释和标记全部消失。

## 基础用法

```bash
# 直接跑，不装
python3 -m promptbook build examples/prompts -o dist

# 或装成命令
pip install -e .
pbk build examples/prompts -o dist
```

常用参数：

| 参数 | 作用 |
| --- | --- |
| `-o/--out` | 输出目录，默认 `dist` |
| `--check` | 只编译不写盘，给 CI 用 |
| `--warn` / `--off` | 超出字数上限只提示 / 不检查，默认 `--strict` 报错 |

## 语法速览

```pbk
<!-- 注释在产物里不会出现 -->

::: 原则 [120]
诚实；不确定时说不确定。
:::

::: 技能
name: {{$name}}

{{$body}}
:::

::: MAIN
# 标题

{{原则}}

{{技能 name="weather" body="调用 get_weather(city) 获取实况。"}}
:::
```

- `::: 名字 [上限]` 开块，单独一行 `:::` 收块，块不能嵌套；
- **产物只来自 `MAIN` 块**，其它块都是定义；没有 `MAIN` 的文件不产出，正好当公共库；
- `{{名字}}` 引用本文件的块，`{{文件#名字}}` 引用别的文件；
- `{{$参数}}` 让块变成模板，调用时写 `名字 参数=值`；值可以是 `"字面量"`、块名，或再套一层 `{{调用}}`；
- 正文里要原样写 `{{` 用 `\{{`，要顶格写 `:::` 就在前面加一格空格。

完整规则见 [语言规范](docs/01_语言规范.md)，实现细节见 [编译器实现](docs/02_编译器实现.md)。英文版见 [docs-en/](docs-en/00_index.md)。

## 编辑器

`.pbk` 的语法高亮，在 Markdown 之上叠加：

- **VS Code** —— [editors/vscode](editors/vscode)
- **Vim / Neovim** —— [editors/vim](editors/vim)

安装方式见 [editors/README.md](editors/README.md)。

## 测试

```bash
python3 -m unittest discover -s tests -t .
```

## 环境

Python 3.10+，零第三方依赖。

## 协议

[MIT](LICENSE)
