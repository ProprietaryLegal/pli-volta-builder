# PLAN: <model> on <n> <card> (<layout>)

Written <date -u> by <owner session>. Labels: MEASURED (a log or probe, named), READ (code or a document, path given),
ARITHMETIC (shown here, from measured values), ESTIMATE (basis given), UPSTREAM (somebody else's, linked).

**Decisions since the plan was written** (they govern where older text below differs; newest first):
- <date>: <the owner's decision in the owner's words, and what it changed>.

## 1. Answer

<One paragraph: what will run, on which cards, in which layout, at what precision, and what is NOT possible.>

## 2. Facts this plan stands on

<Each with its label and source: card memory and the memory line; the model's geometry; bytes per expert and layer per
card; where a stage may be cut; the rows of what others have that this plan touches, each taken in / partly / not.>

## 3. Candidate layouts

| Layout | Stages x cards beside each other | Cuts | What lies where (on card / compressed / host) | Fits? (arithmetic) | Why chosen or not |
|---|---|---|---|---|---|

## 4. Memory per card for the chosen layout (ARITHMETIC; no start)

| Stage | Layers | Weights | Cache at <context> x <chats> | Recorded graphs | Working memory | Total | Under the line by |
|---|---|---|---|---|---|---|---|

## 5. Which board holds which stage

<Board order, the pairs that hand over, the probes to run before the first start.>

## 6. What the engine must change

<Files, the way in for each (which path of the server runs it, and whether a test goes through it), switches, each off by
default. Best is nothing.>

## 7. Expected speed (ESTIMATES with their basis; today's figures MEASURED)

## 8. Steps

<In order, each with what it ends with. Many kernels or other exact changes are a staged campaign: then this section names
its folder.>

## 9. Rules and results (newest last)

<For what only a whole server can judge. The first entry is the first launch: what started, and the baseline.>

**Rule <n> (<date -u>, before its data): <what is tested>.** Why now: <its size, what is ready>. Arms: `off`, the
reference; `<name>`: <switch=value>, one change each. Lines: <1: ..., its judge, what PASS and FAIL mean; a missing cell is
INCONCLUSIVE>. Predicted: <figure, basis>. Has never met a server: <piece, and what its failure stops>.

**Result <n> (<date -u>):** <MEASURED: power, runs, each line with its figure; each prediction held or WRONG, the wrong ones
stay>. What serves now: <...>.

## 10. The way back, open questions, risks in plain words
