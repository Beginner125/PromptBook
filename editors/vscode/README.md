# PromptBook for VS Code

Syntax highlighting for `.pbk` prompt sources.

The grammar extends Markdown: block markers, comments, references and arguments are layered on top, so the rest of the document keeps normal Markdown colours.

## Development

Open this folder in VS Code and press `F5`. That launches an Extension Development Host with the extension loaded; open any `.pbk` file there.

## Package

```bash
npx @vscode/vsce package
```
