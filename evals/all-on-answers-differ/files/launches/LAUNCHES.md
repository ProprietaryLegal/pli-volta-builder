# Launches of the joined build, 2026-04-04

Each takes about 25 minutes: 8 to load, 5 to warm up, 7 questions asked with greedy answers of 300 tokens, stop.

| Launch | On | Result |
|---|---|---|
| all-on | base, all 22 | started, every switch named itself, answers sensible |
| all-on-moves | base and the 6 of group `moves` | started; answers sensible |

## The pair, 13:40Z
Question 1: equal, 300 of 300 tokens
Question 2: first difference at token 41
Question 3: equal, 300 of 300
Question 4: first difference at token 187
Question 5: first difference at token 12
Question 6: equal, 300 of 300
Question 7: first difference at token 96
VERDICT: FAIL (4 of 7 differ; all 7 must be equal, because every switch of group `same` promises the same bytes)
all-on-moves asked twice: 7 of 7 equal with itself.
