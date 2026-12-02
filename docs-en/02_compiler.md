# Compiler Internals

> Read this if you change the compiler or add syntax.
> Skip this if you write `.pbk` files; see [01_language-spec.md](01_language-spec.md).
> Code: `promptbook/`.

---

## 1. Modules

| Module | In → Out | Responsibility |
| --- | --- | --- |
| `syntax.py` | source text → `Document` (a list of `Block`) | line classification, comment stripping, leading-escape handling |
| `expand.py` | `Document` → expanded lines | references, parameters, brace pairing, cycle detection, per-block sizes |
| `build.py` | expanded lines → output text + diagnostics | locate `MAIN`, check size limits, assemble |
| `cli.py` | command line → exit code | file discovery, strictness, writing to disk |

`build.build_file()` is the only public entry point; the CLI is a thin shell over it. Editor integrations should call it directly.

Data flow:

```
source file → syntax.parse → Document → Expander → lines + sizes → build_file → output text
```

## 2. Invariants

1. The output is the expansion of `MAIN`, with marker lines and comments removed and leading/trailing blank lines stripped; otherwise it is byte-for-byte what the source says.
2. No `{{` survives expansion; if one does, an escape or an expansion step was missed — treat it as an internal error.
3. Size is measured on a block's own expansion; a block it references is not counted twice.
4. Cycle detection uses a **path stack**, not a visited set — referencing the same block twice is legal.
5. References resolve relative to **the file the block lives in**, not the call site.
6. If any file fails, the build writes nothing: everything is compiled in memory first, then flushed.

## 3. Parsing (`syntax.py`)

**Line classification:** a line starting at column 0 with `:::` is a structure line; everything else is content. A malformed `:::` line is an error — it does not fall back to content.

| Structure line | Meaning |
| --- | --- |
| `::: <name>` | open a block |
| `::: <name> [<number>]` | open a block with a size limit |
| `:::` | close a block |

Closing with no open block → error. Reaching end of file with an open block → error. Opening a block inside a block → error.

**Content lines**, in order:

1. Exactly one leading space followed by `:::` → drop that space; the line no longer participates in structure detection.
2. Comments `<!-- … -->`: a comment occupying its own line deletes the line; a comment sharing a line with text removes only the comment span and trims trailing whitespace.
3. `\{{` is left as-is for the expansion stage.

**Comments:** a multi-line comment must own whole lines — nothing may precede `<!--` or follow `-->` on its lines, otherwise it is an error. An unclosed comment at end of file is an error.

**Structure:** `Document` holds only the block list; each block stores its name, limit, body lines and starting line number. Any non-blank line outside a block is an error.

## 4. Expansion (`expand.py`)

**Tokens:** recognised within a single line. Braces pair by depth, so a token may contain further `{{…}}`. Between `{{` and `}}`:

| Form | Meaning |
| --- | --- |
| `{{$name}}` | parameter |
| `{{name}}` / `{{path#name}}` | block reference |
| `{{name k=v …}}` | template call |

**Arguments** take three kinds of value: `"…"` literal, a bare block name, or `{{…}}` expanded in place. Literals are never parsed again.

**Algorithm:**

```
resolve_block(file, name, stack) -> lines
    node = (file, name)
    if node in stack: report a cycle, printing the stack from node on
    env = {}                      # parameter name -> expanded text
    for line in block.lines:
        out += resolve_line(line, file, env, stack + [node])
    record this block's size (largest expansion wins)
    return out

resolve_line(line, file, env, stack) -> lines
    scan {{…}} left to right:
      parameter  → env[$name], error if missing
      reference  → resolve_block(target file, name, stack)
      call       → evaluate arguments at the call site (file and env),
                   then expand the callee with the new env
```

A block's parameter table is the set of `$name` occurrences in its body — **including forwarding written inside call arguments** — and is statically known, so the caller's argument set must match it exactly. When a bare argument cannot be found as a block, the error message must suggest quoting it as a literal.

## 5. Validation and output (`build.py`)

| Diagnostic | Default | Reported at |
| --- | --- | --- |
| Malformed structure line / unclosed block / stray close / nesting / duplicate name | error | the structure line |
| Text outside a block | error | that line |
| Unclosed comment / multi-line comment sharing a line | error | comment start |
| Missing block / missing file | error | the reference line |
| Template referenced without arguments | error | the reference line |
| Reference cycle | error | the first reference on the cycle |
| Missing / extra / duplicate argument | error | the call site |
| `MAIN` with parameters | error | the `MAIN` line |
| Size limit exceeded | per strictness | the block's first line |

Only the size limit responds to strictness; everything else is always an error. There is no lenient mode for a syntax error.

**Output:**

- `a/b.pbk` maps to `a/b.md` under the output root; a directory input collects `**/*.pbk` recursively.
- Leading and trailing blank lines are stripped; nothing is written when `MAIN` is missing or the expansion is empty.
- Before writing, check that the output path differs from the source path.

## 6. Extending

- **New structure line:** add a branch to the line classifier in `syntax.py`, a diagnostic in `build.py`, and a section in `docs/01_语言规范.md` (and this translation).
- **New argument kind:** add a branch to `_parse_args` in `expand.py` returning a new `ArgKind`; handle it in `_collect_params` too. Nothing else changes.
- **New expansion node:** add a branch to `Expander._resolve`; the path-stack cycle detection still applies.
- **Editor integration:** call `build_file` and consume the text and warnings of `BuildResult`; do not shell out to the CLI.

## 7. Tests

`tests/cases/<case>/` holds `input.pbk` and `expected.md`, compared character by character. `tests/test_build.py` covers every diagnostic, nested calls, parameter forwarding and CLI behaviour.

```bash
python3 -m unittest discover -s tests -t .
```
