# PromptBook

[简体中文](README.zh-CN.md) | **English**

## What is this?

This project started from a problem and an idea:

1. LLMs can write prompts now, but the output is barely usable — it always needs rework.
2. Prompts written by hand are rarely reusable, and they end up structurally messy.

So I borrowed the way we build software and made a DSL, so we can write prompts the way we write code — and vibe-code them. ^_^

**Roadmap:** keep refining the DSL and build the tooling around it — syntax highlighting, completion, LLM-assisted authoring.

![PromptBook sources with syntax highlighting](assets/demo.png)

## Status

A compiler that turns prompts into reusable, checkable source files, and emits the clean text the model actually reads.

- **Source** `.pbk` — comments, blocks, cross-references, size limits.
- **Output** `.md` — only what the model should see. Comments and markers are gone.

## Usage

```bash
# run without installing
python3 -m promptbook build examples/prompts -o dist

# or install the command
pip install -e .
pbk build examples/prompts -o dist
```

Options:

| Flag | Meaning |
| --- | --- |
| `-o/--out` | output directory, default `dist` |
| `--check` | compile only, write nothing — for CI |
| `--warn` / `--off` | over the size limit: warn / don't check; default `--strict` fails the build |

## Syntax at a glance

```pbk
<!-- comments never reach the model -->

::: principle [120]
Be honest; say so when you are unsure.
:::

::: skill
name: {{$name}}

{{$body}}
:::

::: MAIN
# Title

{{principle}}

{{skill name="weather" body="Call get_weather(city) for current conditions."}}
:::
```

- `::: name [limit]` opens a block, a lone `:::` closes it; blocks cannot nest.
- **The output comes from the `MAIN` block only.** Every other block is a definition. A file without `MAIN` produces nothing — handy as a shared library.
- `{{name}}` references a block in this file; `{{file#name}}` reaches into another file.
- `{{$param}}` turns a block into a template; call it with `name param=value`. A value can be a `"literal"`, a block name, or another `{{call}}`.
- To write `{{` literally, escape it as `\{{`. To write `:::` at the start of a line, indent it by one space.

Full rules: [language spec](docs-en/01_language-spec.md) and [compiler internals](docs-en/02_compiler.md). Chinese originals: [docs/](docs/00_文档导航.md).

## Editors

Syntax highlighting for `.pbk` files, layered on top of Markdown:

- **VS Code** — [editors/vscode](editors/vscode)
- **Vim / Neovim** — [editors/vim](editors/vim)

Details in [editors/README.md](editors/README.md).

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

## Requirements

Python 3.10+, standard library only.

## License

[MIT](LICENSE)
