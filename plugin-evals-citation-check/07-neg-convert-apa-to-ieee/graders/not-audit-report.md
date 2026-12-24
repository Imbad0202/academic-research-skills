---
type: regex
target: last_message
match: not_contains
flags: i
weight: 0.5
---
^(?:(?! {0,3}(?:`{3,}[^`\r\n]*\r?\n|~{3,}))[^\n]*\n| {0,3}(`{3,})[^`\r\n]*\r?\n(?:(?! {0,3}\1`*[ \t]*(?:\r?\n|$))[^\n]*\n)* {0,3}\1`*[ \t]*\r?\n| {0,3}(~{3,})(?!~)[^\r\n]*\r?\n(?:(?! {0,3}\2~*[ \t]*(?:\r?\n|$))[^\n]*\n)* {0,3}\2~*[ \t]*\r?\n)* {0,3}(?:#{1,6}[ \t]+(?=(?:\*\*|__)?(?:Attribution Errors|(?:Citation Audit Report|Citation Error Report|Corrections Made|Items Flagged for Review|引用稽核報告|引用錯誤報告|引用檢查報告)(?:\*\*|__)?[ \t]*[-–—:：|(\[（【][ \t]*\S))(?:(?!\*\*|__)[^\r\n]|(\*\*|__)(?:(?!\*\*|__)[^\r\n])*\3)+(?:\r?\n|$)|(?:#{1,6}[ \t]+)?((?:\*\*|__)?)(?:Citation Audit Report|Citation Error Report|Corrections Made|Items Flagged for Review|引用稽核報告|引用錯誤報告|引用檢查報告)(?:\4[:：]?|[:：]\4)(?:[ \t]+#+)?[ \t]*(?:\r?\n|$))
