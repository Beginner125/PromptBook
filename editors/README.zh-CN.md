# 编辑器支持

[English](README.md) | **简体中文**

`.pbk` 源文件的语法高亮。两个插件都把 PromptBook 的记号叠在 Markdown 之上，标题、列表、代码块照常上色。

| 编辑器 | 目录 |
| --- | --- |
| VS Code | [`vscode/`](vscode/) |
| Vim / Neovim | [`vim/`](vim/) |

## VS Code

不安装也能试：用 VS Code 打开本仓库，按 `F5`，会启动一个已经加载插件的扩展开发宿主。

真要装，先打包再装 VSIX：

```bash
cd editors/vscode
npx @vscode/vsce package
code --install-extension promptbook-0.1.0.vsix
```

## Vim / Neovim

把插件管理器指向 `editors/vim`，或者复制成 pack 目录：

```bash
mkdir -p ~/.vim/pack/promptbook/start
cp -r editors/vim ~/.vim/pack/promptbook/start/promptbook
```

`*.pbk` 会自动识别。想确认，打开一个 `.pbk` 文件跑 `:set filetype?`，应该输出 `pbk`。

## 会高亮什么

- 块标记、块名和 `[上限]`
- 注释，包括和标题同行的注释
- `{{名字}}`、`{{文件#名字}}`、`{{$参数}}`
- 调用里的参数名和引号值
- `\{{` 转义

未覆盖：跳转定义、诊断、补全。那些要语言服务器，不是语法文件能做到的。

已知限制：代码围栏里的 `{{…}}` 也会被当成引用高亮，因为注入层分不清围栏内外。
