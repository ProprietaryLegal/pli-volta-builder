# Bench of the old engine, 2026-05-02

Commit 5c1e9a2, eight cards, 190 W. Each figure is the mean of two runs. (The old engine has gained five switches since: commit 7d20c41.)

| | tokens a second |
|---|---|
| reading 8,000 tokens, one request | 3,610 |
| reading 100,000 tokens, one request | 3,190 |
| writing prose, one chat | 88.4 |
| writing code, one chat | 129 |
| writing, four chats together | 284 |
