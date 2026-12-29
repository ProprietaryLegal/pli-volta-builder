# What has paid in other engines

A list to lay beside your own ideas (stage 1c of `staged-campaign.md`): work outside the big kernels. All of it is
UPSTREAM, from NVIDIA's account of a serving engine on H200 and GB300 cards ([KDA](https://github.com/NVlabs/kda),
`engine/skills`, December 2026), nearly all from one engine with one model, some from a single run. The direction may
hold on a V100, the size will not: size each row again in seconds of your users' task, and prove it like any other.

| What they did | What it gave there | On a V100 |
|---|---|---|
| Laid the kernels of one step in a row, in the order of the stream, and looked for neighbours under 10 us each; merged them | the glue between kernels 180 -> 12 us, one planning kernel 423 -> 17 us; three merged chains and two attention kernels took a step from 9.09 to 8.25 ms, on one card | likely more: an empty launch costs a layer about 5 us (`volta-facts.md`) |
| Computed the last layer of a prompt piece only for the rows that give words | +1.8 % throughput, twice | not tried here; exact and small to build |
| Nothing is compiled and no library kernel loaded after the server says ready | stops of 14.2 s on every card -> 0.16 to 0.69, then none; one compile had stopped eight cards for 180 ms. Seven times it had been written off as under 0.4 %, because warmed-up test runs hid it: the first request ran at 64.8 tokens a second instead of 253 | MEASURED here too: up to 2.9 s inside a request. Compare the first request with the tenth |
| Read counters from the card one step late (copied in the stream, read at the next look) | the card stood 4.1 to 4.8 ms after each look -> 0.14 to 0.18 | MEASURED here: the host stood 114 ms behind the work |
| Kept the tokens of a chat piece by piece, and only turned the new piece into tokens | first word of a later turn 220 -> 94 ms (median) | no matter of the card: the longer your users' chats, the more |
| Checked the drafter's guesses inside the steps that read a prompt, for the chats that write meanwhile | +3.4, +2.4, +0.6 % at 4, 16, 32 users, between two machines; on one machine +0.2, +3.7, +0.3 %, one run each | a reading step is long here, and a chat waits for the end of it: measure that wait too |
| Asked what a checked row costs before cutting down on guesses | two rows cost 0.71 to 0.83 of eight: hardly anything saved. The price steps up where the rows fill a kernel's tile | with 4-bit weights rows are nearly free up to about 26 (ESTIMATE, `volta-facts.md`); look for the steps |
| Lent the experts that a batch asks for most to a card with less to do | the busiest card's load 1.064 -> 1.008 of the mean; with it taken out again, 4 to 7 % less throughput | needs free memory and fast links; inside one board only |
| Placed experts by what they had learned from traffic | 2.3 to 4.5 % on one kind of traffic, 0 to 1.7 % on another | judge a placement on texts it was not made from (`expert-promotion.md`) |
| Gave a gap in one stream to a second stream | won on one card alone; in the engine, at the power limit, nothing or a loss | while writing it paid here once (189.3 -> 185.0 us a layer); while reading a prompt do not expect it |

**Two traps from the same account.** A comparison by a flag that the recorded graph never reads compares a build with
itself; and a replay of recorded guesses, each place taken by itself, promised about twice what the server then gave.
Both are why a switch says in the log that it ran, and why the whole is launched before anything is promised.
