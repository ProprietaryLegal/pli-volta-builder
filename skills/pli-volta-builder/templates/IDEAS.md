# Ideas for <build name>: everything that could make it faster

Kept by the owner session; agents write new ideas into their diaries, not here. Every idea has a row, also the ones that
failed: a row that is missing is an idea somebody will build twice. Updated <date -u>.

**What others have comes first** and is not in this list: `upstream.py table` shows it, `upstream.py check` what is still
open. Swept <date -u>, up to <commit> of <engine>. Nothing below is built while something there fits and is not in.

## The unit: one typical task of the users

From <where: averages of real use, date; or assumed, because nothing is recorded>. One task = <40,000> tokens read cold, <10> turns that add <1,000> tokens
each on a chat of <60,000>, <6,000> tokens written at <3> tokens a round = <2,000> rounds. Today <60> s: reading
<12>, first words of the turns <8>, writing <40>.

`seconds a task = (ms a round x rounds + ms a turn x turns + ms per 1,000 tokens read x thousands of tokens) / 1,000`

## The list, largest first

| # | What it does (in words the owner understands) | From | Answers | Seconds a task, and the arithmetic | Card memory | The test on a card that decides it | State |
|---|---|---|---|---|---|---|---|
| 1 | <the four small programs that choose the experts become one> | <own recording of date> | same | <0.12 ms x 2,000 rounds = 0.24> | 0 | <whole layer replayed, laps> | <building: name, since> |
| 2 | <...> | <repository, commit, licence> | moves | <...> | <...> | <...> | waiting |

State is one of: `waiting` · `building` (who, since when) · `merged` (date; promised ms) · `closed` (the number
that closed it, or the reason another reader can check, and what would open it again) · `needs the owner` (which gate)
· `does not apply here` (why: cards, stages, row counts, format).

## Sibling builds, row by row

One table for each sibling build: every optimization it has or ever tried. No summary in place of rows. Before a row is
"never tried" here: look in the switches and in the code, not only in this list.

| Theirs | There (serving / failed and why / never tried), its figure | Here (in / carries over: row # / does not, because ...) | Its size here, from our own layers, rounds and chunks |
|---|---|---|---|

## Read by hand: what is not on GitHub, or lies under a pull request

| Page (the model's, the drafter's, a forum, a paper, a discussion) | Read on | What could fit us, and whose figure under which conditions | Row # |
|---|---|---|---|

## Where time still goes and nobody has an idea

<From the last recorded pass: the largest pieces without a row above. The next research starts here.>
