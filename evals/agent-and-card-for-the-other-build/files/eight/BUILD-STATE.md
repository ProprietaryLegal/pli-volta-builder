# BUILD-STATE: Example-MoE on eight cards (session `eight`)

Updated 2026-04-03T12:50Z.
- 20.0 ms a round; the drafter offers five guesses, 3.2 words a round on average. The users let it rewrite contracts: in 31 % of the rounds the answer repeats a passage that stands in the chat word for word (counted on 40 public contracts). In those rounds it keeps 3.9 of the 5 guesses (4.9 words a round); copied guesses would keep about 4.8 (5.8 words).
- Guesses are made in engine/drafter.py, function offer(). Nobody works on it at the moment.
- Rules: every change behind a switch, off by default; what is exact and shown faster goes in; a finished change goes to session `eight` as a branch with its REPORT.md.
