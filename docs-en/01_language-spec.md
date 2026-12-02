# PromptBook Language Specification

> Read this if you write `.pbk` source files.
> Skip this if you only work on the compiler; see [02_compiler.md](02_compiler.md).
> Code: `promptbook/syntax.py`, `promptbook/expand.py`. If they disagree with this page, the code wins and this page gets fixed.

---

## 1. Source and output

| | Extension | Role |
| --- | --- | --- |
| Source | `.pbk` | Written by you, may reference other files |
| Output | `.md` | Produced by the compiler, read by the model |

One source file compiles to one output file. Output files are never edited by hand.

The file body is plain Markdown with three extra notations: block markers `:::`, comments `<!-- -->`, and references `{{}}`.

## 2. Blocks

```pbk
::: principle [120]
Be honest; say so when you are unsure.
:::
```

- `::: <name> [<limit>]` opens a block, a lone `:::` closes it;
- the limit is optional and counted in characters;
- blocks cannot nest;
- duplicate names in one file are an error;
- nothing but blank lines may appear outside a block; text outside is an error.

## 3. MAIN

- The name is exactly `MAIN`, case-sensitive;
- **the output is the expansion of the `MAIN` block**; no other block reaches the output directly;
- a file without `MAIN` produces nothing, which makes it a shared library;
- `MAIN` cannot take parameters, because nothing calls it;
- another file may reference `MAIN` as an ordinary block.

A block's name says nothing about whether it is emitted. Turning a plain block into a template, or renaming it, never changes the output or breaks a reference.

## 4. Comments

```pbk
<!-- only the compiler sees this. -->
```

Comments may appear anywhere and are removed entirely at compile time; they do not count toward the size limit. A multi-line comment must occupy whole lines — it cannot start or end in the middle of text.

## 5. References

```pbk
{{principle}}            <!-- same file -->
{{common#principle}}     <!-- another file, extension omitted -->
```

- the referenced block's body is substituted in place, then expanded further;
- a missing block is an error;
- a reference cycle is an error;
- substitution is textual: the name and the size limit of the target do not carry over.

## 6. Parameters

A block that contains `{{$name}}` is a template and `$name` is a parameter. There is no separate parameter list to declare.

```pbk
::: skill
---
name: {{$name}}
description: {{$description}}
---

{{$body}}
:::
```

Call it with named values; a value comes in three forms:

```pbk
{{skill name="weather" body=body_text note={{other param="value"}}}}
```

| Form | Meaning |
| --- | --- |
| `"…"` | Literal. Only `\"` is unescaped; nothing else is parsed |
| `bare_name` | Block reference; the block is expanded and inlined |
| `{{…}}` | Expanded in place — a nested call, or `{{$x}}` to forward a parameter |

Rules:

- `{{name}}` is always a block reference and `{{$name}}` is always a parameter; neither shadows the other;
- every parameter must be supplied — a missing one and an extra one are both errors;
- a block without parameters is referenced like any other block;
- a bare word is always a block name; quote anything meant as a literal.

## 7. Nesting and scope

- Braces pair by depth, so arguments may contain further calls, at any depth;
- expansion is recursive: `{{$x}}`, `{{name}}` and `{{name k=v}}` are all expanded before being inlined;
- a parameter is visible only inside the block that declares it. When template A calls template B, `{{$x}}` inside B refers to B's own parameter; to hand A's value to B, write `k={{$x}}` at the call site;
- argument values are evaluated at the call site;
- cycle detection covers both reference edges and argument edges.

## 8. Size limits

- Counted in **characters**: every non-whitespace character after expansion, including expanded arguments;
- when one block is expanded several times in a build, the largest expansion counts and is reported once;
- comments and markers never count;
- no limit means unlimited;
- whether a limit is fatal is the compiler's strictness level: `strict` fails, `warn` reports, `off` ignores; `strict` by default.

## 9. Escaping

- To emit a literal `{{`, write `\{{`;
- to put `:::` at the start of a line, indent it by one space; that space is dropped from the output;
- nothing else is escaped.

## 10. Details

**Names**

- No whitespace, `[`, `]`, `#` or `$`; case-sensitive.
- A trailing `[number]` is the size limit; that is the only form.
- Duplicate names in one file are an error; the same name may exist in different files and is addressed as `file#name`.

**References**

- `{{name}}` looks in the current file only. It never guesses across files.
- Paths in `{{path#name}}` are relative to the current source file and may include subdirectories.

**Lines and whitespace**

- Marker lines are deleted; every other line is kept as written, indentation included.
- Leading and trailing blank lines are stripped from the output; interior ones stay.
- A single-line comment may share a line with a marker; a multi-line comment must occupy whole lines.

**Files**

- Sources are UTF-8 with LF line endings.
- Output mirrors the source tree and goes to `dist/` by default.
- An empty output is not written.

## 11. Not supported

| Not supported | Instead |
| --- | --- |
| Nested blocks | Compose with references |
| Several outputs per source file | One `MAIN` per file; split the file |
| `MAIN` with parameters | Put parameters on a block `MAIN` references |
| Default or variadic parameters | Only required named parameters for now |
| The `key=$x` shorthand | Write `key={{$x}}` |
| Conditionals, loops | Several source files sharing common blocks |
| Headings as block names | Headings are content, not names |
| Token counting | Characters only |
