# Rule: <SWITCH_NAME>, <one line>

Written <date -u>, before any measurement. What is below the line "Results" was added later and changes nothing above
it.

| | |
|---|---|
| What it changes | <function, file, which layers and cards, which row counts> |
| Answers | `same` (which sums, which order, where values are rounded: unchanged) or `moves` (what moves, and why it should be no worse) |
| Size | <0.12 ms a round x 2,000 rounds = 0.24 s a task; the arithmetic of the 0.12> |
| Card memory | <MiB a card as the card shows it, with and without the switch, after everything that the server loads before it, on every card where it runs> |
| Needs / refuses | <other switches> |

## The test

1. **It is another program:** `machine_code.py compare OLD NEW --want other`.
2. **The answers:** <inputs: captured from ..., drawn how; shapes; how many words will be compared> against <the library
   that serves, sha256>. PASS: every word equal. For `moves`: mean and largest error against an FP32 sum no larger than
   that of today's kernel on the same inputs.
3. **Broken on purpose:** <five faults, each in one line, where each is caught: card or processors>. PASS:
   `make_broken.py` ends with 0.
4. **Checkers:** memcheck at <shapes>; racecheck and synccheck <yes / not needed because ...>. PASS: 0 errors.
5. **Time alone:** <a recorded layer / a step of the prompt>, by turns, <5> laps of <200> replays. PASS: `by_turns.py`
   says SHOWN FASTER.
6. **Time in the pass:** <the whole round / the whole read>, by turns. PASS: SHOWN FASTER. Where 5 and 6 differ, 6
   decides.
7. **In the engine:** switch off, the machine code and the calls are the old ones; switch on, the log says so at its
   first real work (`<NAME> ran: <shape>`).

INCONCLUSIVE: <what would make each of these undecidable>. It is no pass.

## Prediction

<353 -> 341 us a layer, 9.8 -> 9.4 ms a round. If it is more than 350, the reason I gave is wrong, and ... >

---
## Results

<date -u>: <figure, file of the output, held or WRONG, and what that says>
