# <Build name>: <model> on <eight V100-SXM2 32 GB cards> (<two stages of four>)

<The owner's byline, as on their other pages.>

<Two or three sentences: what it is, how much of the model lies on the cards and in which format, how many chats of which length, which
interface it speaks.> It writes about {{write_prose_1000_0_write_per_s:,.0f}} tokens a second (prose, one chat) and has the first word on a new text of 128,000 tokens after {{read_128000_first_s:.1f}} seconds.

**The weights: [<name>](<URL of the weights' page>).** The scripts here download them. <While an upload still runs: say so, and what the scripts do until it is through.>

> <If this repository held an older build: what it was, and the branch and the tag that keep it.>

## Run it

```bash
git clone <URL of this page> build && cd build
<the system's packages, from a list in the repository>
scripts/install.sh        # looks at the machine, builds, downloads, starts, asks one question
```

You need <cards and how they are linked, driver from .. to .., main memory, free drive in GB>. Every step alone, the settings, and what to do when one
fails: <RUNNING.md>. On {{date}} we took these steps on our own cards: a fresh clone, no program made before, the weights not in memory. It answered after
{{first_start_min:.0f}} minutes, the second time after {{second_start_min:.0f}}. Not part of that: <the download, another machine, another driver>.

## Speed

<8 x Tesla V100-SXM2-32GB, watts a card on each board, memory clock>, commit `{{commit}}`, {{date}}, nothing else at work on the machine. Each figure is
the mean of its runs; two runs differ by <1 to 3> %. The script: <path>.

| New text, tokens | First word after | Tokens a second |
|---:|---:|---:|
| 1,000 | {{read_1000_first_s:.2f}} s | {{read_1000_read_per_s:,.0f}} |
| 16,000 | {{read_16000_first_s:.1f}} s | {{read_16000_read_per_s:,.0f}} |
| 61,000 | {{read_61000_first_s:.1f}} s | {{read_61000_read_per_s:,.0f}} |
| 128,000 | {{read_128000_first_s:.1f}} s | {{read_128000_read_per_s:,.0f}} |

<What makes the same read slower here, with its figure: other long chats that are kept, for example.>
In a chat of 128,000 tokens a question of 900 more has its first word after {{turn_900_first_s:.2f}} s, one of 4,200 after {{turn_4200_first_s:.2f}} s.

| Writing, one chat, tokens a second | Prose | Law | Code | Reasoning |
|---|---:|---:|---:|---:|
| after 1,000 tokens | {{write_prose_1000_0_write_per_s:,.0f}} | {{write_law_1000_0_write_per_s:,.0f}} | {{write_code_1000_0_write_per_s:,.0f}} | {{write_reasoning_1000_0_write_per_s:,.0f}} |
| after 128,000 tokens | {{write_prose_128000_0_write_per_s:,.0f}} | {{write_law_128000_0_write_per_s:,.0f}} | {{write_code_128000_0_write_per_s:,.0f}} | {{write_reasoning_128000_0_write_per_s:,.0f}} |

| Chats writing at once | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| tokens a second in sum | {{together_1_write_per_s:,.0f}} | {{together_2_write_per_s:,.0f}} | {{together_3_write_per_s:,.0f}} | {{together_4_write_per_s:,.0f}} |

## Quality

<Compared with what, on which public texts and question sets, how many; how far apart two runs, and two builds with the same weights, are anyway. A rule of
your own that said no, or a small loss that was shown, stands here with its figure and its date.>

## How it is built

<The layout in one picture; what made the difference, three to five things with what each gave; where the kernels, the engine's changes and the switches lie.>

## Limits

<Longest chat; what fails and how it shows; what was never tested; what is not published, and that the build does not need it.>

## Licence and thanks

<The licence of the code; the model's own licence; every project this stands on, by handle and link. The full list: CREDITS.md.>
