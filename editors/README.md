# Editor support

**English** | [简体中文](README.zh-CN.md)

Syntax highlighting for `.pbk` sources. Both plugins layer PromptBook markers on top of Markdown, so headings, lists and code fences keep their normal colours.

| Editor | Path |
| --- | --- |
| VS Code | [`vscode/`](vscode/) |
| Vim / Neovim | [`vim/`](vim/) |

## VS Code

Try it without installing: open this repository in VS Code and press `F5`, which starts an Extension Development Host with the plugin loaded.

To install for real, package it and install the VSIX:

```bash
cd editors/vscode
npx @vscode/vsce package
code --install-extension promptbook-0.1.0.vsix
```

## Vim / Neovim

Point your plugin manager at `editors/vim`, or copy it into a pack directory:

```bash
mkdir -p ~/.vim/pack/promptbook/start
cp -r editors/vim ~/.vim/pack/promptbook/start/promptbook
```

`*.pbk` is detected automatically. To check, open a `.pbk` file and run `:set filetype?` — it should print `pbk`.

## What gets highlighted

- block markers, block names and `[limit]`
- comments, including comments sharing a line with a heading
- `{{name}}`, `{{file#name}}` and `{{$param}}`
- argument keys and quoted values inside a call
- `\{{` escapes

Not covered: jump-to-definition, diagnostics and completion. Those need a language server, not a grammar.

Known limitation: inside fenced code blocks, `{{…}}` is still highlighted as a reference, because injection cannot tell fence from prose.
