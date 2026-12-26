# Rule: <SWITCH_NAME>, <one line>

Written <date -u>, before any measurement. What is below the line "Results" was added later and changes nothing above
it.

| | |
|---|---|
| What it changes | <function, file, which layers and stages, which row counts> |
| Answers | `same` (which sums, which order, where values are rounded: unchanged) or `moves` (what moves, and why it should be no worse) |
| Size | <0.12 ms a round x 2,000 rounds = 0.24 s a task; the arithmetic of the 0.12> |
| Card memory | <MiB a card as the card shows it, with the switch and without, after everything that the server loads before it, on every stage where it runs. Measured with one part alone a saving can be a loss in the server, and a weight that is replaced stays until nobody holds it> |
| Needs / refuses | <other switches> |

## The test
1. **Bytes:** <inputs: captured from ..., drawn how; shapes; how many words will be compared> against <the library
   that serves, sha256>. PASS: every word equal. For `moves`: mean and largest error against an FP32 sum no larger
   than that of today's kernel on the same inputs.
2. **Broken on purpose:** <five faults, each in one line, where each is caught (card or processors)>. PASS: each one
   is caught.
3. **Checkers:** memcheck at <shapes>; racecheck and synccheck <yes / not needed because ...>. PASS: 0 errors.
4. **Time:** <a whole recorded layer / a step of the prompt>, old and new in turn, <5> laps of <200> replays. PASS:
   shorter in every lap by more than the old form's own spread (`speed_band.py laps`).
5. **In the engine:** switch off: the machine code and the calls are the old ones. Switch on: the log says so at its first real work (`<NAME> ran: <shape>`).

INCONCLUSIVE: <what would make each of these undecidable>. It is no pass.

## Prediction
<353 -> 341 us a layer. If it is more than 350, the reason I gave is wrong, and ... >

---
## Results
<date -u>: <figure, file of the output, held or WRONG, and what that says>
