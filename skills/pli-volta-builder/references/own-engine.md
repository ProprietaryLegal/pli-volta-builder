# An engine of one's own

For the day the owner wants one, or a recorded pass shows that the engine around the kernels is what is left. Ours is
public: the [V100 Megaspeed Honeypot engine](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-Engine), Rust
and CUDA, Apache-2.0, designed in its `docs/DESIGN.md`. Run it, or take parts of it, before you write another: a new
model there is one more family, a layout for its files and the few kernels that nothing covers.

## When it pays

- The cards wait for the host between rounds; or a limit of the engine is in the way (one chat a step, one place of the
  cache for each chat, ten minutes for a start); and more than one build will stand on it.
- It does not pay where the products are far from their limit: the same kernels are as slow in a new engine.
- **The price is days in which everything is slower.** With a scheduler and a card layer of our own to begin with, and a
  dozen agents and more, the first model ran whole on one V100 after four hours, all four answered rightly after twelve,
  the first could take over after twenty-five, and others were not ready after a day and a half (MEASURED, December
  2026). What is slower than what the owner has is neither served nor published.

## In which order

1. **What may be copied.** Read the licence of every engine you know from *at each revision*: it can change. Text comes
   only from the last revision whose licence allows it, with its notice in the file and a line in `CREDITS.md` in the
   same commit; from later ones come ideas and figures. A test looks for files without a source.
2. **The four seams, before the code behind them:**
   - web door and engine speak of tokens, never of text;
   - an order to the cards says everything, and all cards get the same orders in the same sequence, so that a card
     decides nothing;
   - the kernels are called through one definition (below);
   - a model is one file a card, laid out as the card's memory, whose head says what it is.
3. **A card on the processor,** slow and in plain code, and a stand-in for the whole server. Scheduler, web door, saved
   chats and stops are tested on them before the first kernel is there. The list of a round's launches is worked out
   without a card, and a test asks of it: does every size fit, is anything read that nobody wrote?
4. **One model, one card, right to the last word;** then its speed; then several cards; then the next model. What a
   second model could use goes to the common part.
5. **A full house on the first evening:** eight chats at once, a stop, a second start. Only that showed us that a card's
   thread looked at the clock before it looked into its letter box, and ended a healthy server.

One agent has one of these pieces whole: the web door, the scheduler, the loader, the kernels, a model on its cards.

## One definition for both sides of a call

The best decision of ours. Each library has a small text file, and a program makes the C header and the other language's
half from it:

    door rms "RMS norm of whole rows; the sum in FP32, one rounding"
      rows    i32 1..=4096
      width   i32
      input   in    half [rows][width]
      weight  in    half [width]
      output  out   half [rows][width]

Names, types, limits, sizes and who writes what stand there once. The library carries the file's fingerprint, and one
that does not fit is refused at the start: with some twenty agents at work that stopped an old library four times in two
days, before it could give a wrong word. A launch is plain data until it runs, so the test of point 3 reads the same
file.

## What it must hold

- **A kernel's door puts its work into the queue and returns.** It never waits, allocates, reads the environment or
  falls back to another way. Which door is called at how many rows is decided in one place that everybody can read.
- **Everything is taken at the start:** memory, queues, recorded rounds, every kernel launched once. While it serves
  nothing is allocated.
- **A row's result never depends on who stands beside it.** Where the last digit does move (long pieces, another number
  of cards) stands in the design page.
- **Health is a round that was completed a moment ago,** not a process that lives. There is a clock on every wait. The
  first fault ends everything with its reason, and it is started again from outside.
- **What the start measures decides for the server's whole life.** So it times its rounds with rows like the users',
  goes through the whole list twice, and refuses a card that comes late.
- **No switches.** One way for each thing; the older one lies in git, and old against new is two frozen copies by turns.
- **No near-copy behind a new door.** When a change brings a program that does almost what one of yours does, the choice
  goes behind the old door. One joining of ours came out 654 lines shorter that way.
- **It runs only from a frozen copy,** named by what it holds. A library that is written over while a server has it open
  is a crash.
- **A plan for memory that a test can call:** what each card holds, how many chats fit, what is left. A server that
  learned recorded rounds as it went ran out of card memory after four minutes with sixteen changing chats.
