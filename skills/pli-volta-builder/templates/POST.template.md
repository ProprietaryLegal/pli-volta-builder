<!-- A draft for the owner, who posts it under their own name. Nobody else posts it. Delete these notes before that.
     One post may cover two builds; then both have been benched, and each stands on its own figures: no "build A beats build B".
     Before it goes out: `fill_page.py fill`, `boundary_check.py`, one reader who did not write it, every link opened from a browser that is not logged in. -->

Title: <what it is, on which cards, at what speed: "<model> on eight V100s: <n> tok/s reading, <n> tok/s writing">

<Two sentences: what I have, what I wanted from it, what works now.>

**The machine:** <cards, links, processors, memory, power at the wall>.
**The model:** <name, format, bits, longest context, how it is spread over the cards>.

| | Tokens a second |
|---|---|
| Reading a new text of 1,000 / 16,000 / 128,000 tokens | {{read_1000_read_per_s:,.0f}} / {{read_16000_read_per_s:,.0f}} / {{read_128000_read_per_s:,.0f}} |
| Writing, one chat, prose / code | {{write_prose_1000_0_write_per_s:,.0f}} / {{write_code_1000_0_write_per_s:,.0f}} |
| Writing, two / four chats at once, in sum | {{together_2_write_per_s:,.0f}} / {{together_4_write_per_s:,.0f}} |

First word on a chat of {{turn_context:,}} tokens after a new question: {{turn_900_first_s:.2f}} s. Measured {{bench_date}}, <watts a card>, nothing else running, the script is in the repository.

**What made the difference:** <three to five things in plain words, with what each gave; one that failed>.
**What it cannot do:** <honest limits; what you need that others may not have>.
**Quality:** <scores beside the original, one line>.

Code: <link>. Weights: <link>. Standing on: <handles whose work it is built on>.

<A question to the readers you really want answered.>

Pictures: <one chart of speed by length, one of the machine, one of how the model lies on the cards>; each with a line that says what it shows and when it was measured.
Questions that will come, with answers ready: <why these cards; what it costs in power; why not newer cards; can it run on N cards; how do I start>.
