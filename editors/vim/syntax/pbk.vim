" Vim syntax file
" Language: PromptBook (.pbk)
" 正文是 Markdown，先继承它的高亮，再叠加 .pbk 自己的记号。

if exists('b:current_syntax')
  finish
endif

runtime! syntax/markdown.vim
unlet! b:current_syntax

syntax case match

" 注释
syntax region pbkComment start=/<!--/ end=/-->/ contains=@Spell

" 块标记：::: 名字 [上限]，以及单独一行的 :::
syntax match pbkBlockStart /^:::/ nextgroup=pbkBlockName skipwhite
syntax match pbkBlockName /[^[:space:]\[\]#$]\+/ contained nextgroup=pbkBlockLimit skipwhite
syntax match pbkBlockLimit /\[\d\+\]/ contained
syntax match pbkBlockEnd /^:::\s*$/

" 引用与参数
syntax match pbkEscape /\\{{/
syntax region pbkReference start=/{{/ end=/}}/ oneline keepend contains=pbkParam,pbkArgKey,pbkString
syntax match pbkParam /\$\S\{-}\ze\%(\s\|}}\)/ contained
syntax match pbkArgKey /[^[:space:]=]\+\ze=/ contained
syntax match pbkString /"[^"]*"/ contained

highlight default link pbkComment Comment
highlight default link pbkBlockStart Operator
highlight default link pbkBlockName Function
highlight default link pbkBlockLimit Number
highlight default link pbkBlockEnd Operator
highlight default link pbkEscape SpecialChar
highlight default link pbkReference Identifier
highlight default link pbkParam Special
highlight default link pbkArgKey Title
highlight default link pbkString String

let b:current_syntax = 'pbk'
let b:undo_syntax = 'unlet! b:current_syntax'
