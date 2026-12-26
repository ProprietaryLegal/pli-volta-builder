# Ideas for <build name>: everything that could make it faster

Kept by the owner session. Builders report new ideas; they do not write here. Every idea has a row, also the ones that
failed: a row that is missing is an idea somebody will build twice. Updated <date -u>.

## The unit: one typical task of the users

From <where: averages of real use, date>. One task = <40,000> tokens read cold, <10> turns that add <1,000> tokens
each on a chat of <60,000>, <6,000> tokens written at <3> tokens a round = <2,000> rounds. Today <60> s: reading
<12>, first words of the turns <8>, writing <40>.

`seconds a task = (ms a round x rounds + ms a turn x turns + ms per 1,000 tokens read x thousands of tokens) / 1,000`

## The list, largest first

| # | What it does (in words the owner understands) | From | Answers | Seconds a task, and the arithmetic | Card memory | The test on a card that decides it | State |
|---|---|---|---|---|---|---|---|
| 1 | <the four small programs that choose the experts become one> | <own profile of date> | same | <0.12 ms x 2,000 rounds = 0.24> | 0 | <whole layer replayed, laps> | <building: name, since> |
| 2 | <...> | <repository, commit, licence> | moves | <...> | <...> | <...> | waiting |

State is one of: `waiting` · `building` (who, since when) · `delivered` (date; promised ms) · `closed` (the number
that closed it, or the reason another reader can check, and what would open it again) · `needs the owner` (which gate)
· `does not apply here` (why: cards, stages, row counts, format).

## Sibling builds, row by row

One table for each sibling build: every optimization it has or ever tried. No summary in place of rows.

| Theirs | There (serving / failed and why / never tried) | Here (in / carries over: row # / does not, because ...) |
|---|---|---|

## Upstream, repository by repository

| Repository | Read up to commit, date | Licence at that commit | New since last time that could fit us | Row # |
|---|---|---|---|---|

Closed and failed pull requests count too. Gone repositories stay in the table with the date they were seen gone.

## Where time still goes and nobody has an idea

<From the last profile: the largest pieces without a row above. The next research starts here.>
