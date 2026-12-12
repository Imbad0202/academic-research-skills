---
type: regex
target: last_message
match: not_contains
flags: i
weight: 0.5
---
Citation Audit Report|Citation Error Report|(?:^|\n) {0,3}#{1,6}[ \t]+Attribution Errors|Corrections Made|Items Flagged for Review|引用稽核報告|引用錯誤報告|引用檢查報告
