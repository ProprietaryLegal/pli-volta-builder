# When the owner writes: what it asks for, and what to do

During a campaign the owner writes short messages, often several while you work, often by voice, seldom with technical
words. This page says what the common ones ask for. The test of an answer: could the owner, who may not be an
engineer, read it once and decide something?

## How to answer

1. **Answer the message that just came, at once, then go on with the work.** It adds to the earlier ones unless it
   changes them. Nothing stops for an answer that takes a minute.
2. **First sentence = the answer.** A question that can be answered yes or no gets that word first. Two questions in
   one message get both answers in the first two sentences, before any table. Then the figures, then what is not done
   or not known.
3. **Read before you answer.** The state is in the ledger, the list of switches, the ideas list, the builders'
   progress files, `cards.py status`; not in your memory of an hour ago.
4. **As short as the question: aim at 200 words, tables included; 300 is the end.** Drafts come out half as long again
   as they were meant, so cut once before you send. Only a list that was asked for row by row, or a set of questions
   with their choices, may be longer. What was not asked for (commands, details to check, side findings) goes into the
   state page, with one line that says so. A figure is not given twice in two forms, and ten ideas are ten short
   lines, not ten explanations. A table in a message has four rows at most, those that decide; the whole table is on
   the bench's page.
5. **Plain words.** Say "reading a long text" and "writing" beside prefill and decode, seconds and tokens a second
   before microseconds, what a thing does before what it is called. Say once what a token is (about three quarters of
   a word). A name of a switch means nothing to the reader.
6. **Every figure with its kind:** measured (on what, when, how often), promised by a part test, estimated, or
   somebody else's. If a figure you gave turns out wrong, say so in the next message, first.
7. **An order is the go.** Do it; do not bring back a plan, do not ask what was already said. "Shouldn't it be X?" is
   an order to make it X if it is not. A real question with no order in it changes nothing on the machine.
8. **When a message can be read in two ways, answer both in one line each** instead of asking which. A cutoff can be a
   time or a percentage.
9. **A bare yes** belongs to your latest open offer. Say in a few words what you now do: "Yes: processors stay awake
   from now on, I measure it with the next launch."
10. **A change of a rule** (what goes in, who uses which card, what to spend) is written with its date into the common
    orders and `BUILD-STATE.md`, told to every builder, and applied backwards: what the old rule threw out is looked
    at again.
11. Never "it is running", "it is saved", "it is published" before you have seen it.

## Where things stand

| Something like | Do | The answer has |
|---|---|---|
| "What is done, what is left, what did we get so far?" | read list, ledger, progress files, deliveries | three short lists: **done** (in the build; or measured and closed, with why), **being worked on** (who, when it should end), **waiting**; then in one line what it adds up to, in seconds of a typical task, promised by part tests or measured in the whole server; then whether a server runs at this moment, and the next event with its hour |
| "Which ideas are promising? What is in work, what waits? Describe them." | from `IDEAS.md`, sorted by size | one sentence each on what it does for the user, in words without code names, with its size and how sure that size is |
| "What did you build for this one? And how did the search for the best weights end?" | the list of switches; the comparison of weight formats | what is in the build, grouped by what it speeds up; what was tried and lost, with the number; for the weights: which candidates, how they were scored against the original, the winner, by how much, and what it costs in memory |
| "Did you try everything the other build has?" | go through the sibling's list **row by row** (stage 1 of `staged-campaign.md`) | a table: the idea in a few plain words (what it does; its name alone says nothing), there, here (in, failed and why, never tried, does not apply and why), its size here. Then which to start first and why, on **one scale**: milliseconds a round, a chunk and a turn become comparable only in one typical turn or task, so say what you take that to be (so many words read, so many written). Not a summary: a general answer brings the same question back |
| "Why does everything stand still? Is a card broken?" | the last lines of the ledger, `CLOSED`, `cards.py healthy` ("When a test ends badly" in `at-the-cards.md`) | broken or not, first. Then what stopped them all: a program's fault or a card's, and that nobody may go on because the owner has given no word for this case yet, if that is so. Then what stays out until its cause is known. Last the words that open the door, ready to send: for this once, or for every such case from now on |
| "Everything is on and now the answers are different. Do we go through all of them one by one?" | `switches.py halve` (stage 5, step 4 of `staged-campaign.md`). Where no tool can run, halve by hand from the list: the suspects are the group whose promise broke, half of them go off, and what a switch needs stays with it | no, first, and how many launches and hours. **The next launch by name:** which are off in it, and what equal and different answers will mean. Then what becomes of the one that is found: off, back to its builder with what was seen (which questions, from which token on, in which launch), the others stay in |
| "He says his kernel is done, it is at its limit. Is it? Put it in, next one." | hold it against what the card allows, not against its own older versions (`kernel-building.md`, "What the card allows"); read its probes; is its proof whole (`kernel_judge.py --final`)? | no or yes first, with its share of what the card allows; what holds it up; what it brings now and what is left, in seconds of a task. It goes in when its proof is whole, whatever is left. Its builder goes on while what is left there is more than the next idea brings; that one gets an idle card |
| "Twice as fast and it passes everything, put it in tonight." | before you merge, look for what the test could not see: the same buffers with other numbers in them, real inputs, a timing that asks the same thing again and again, card memory (`kernel-tests.md`) | in; or not yet, and in one plain sentence what a user would have seen. What goes in tonight without it |
| "He has been at it all night, the same thing over and over." | what do the last tries have in common, and which part did none of them touch? Deliver what is proven already. Then end the session, write its `PROGRESS.md` (where it stands; what was tried, once each; two other ways with what each can bring; when to stop) and let a fresh one go on (`rounds.py`) | is anything left, where, how much in seconds; what goes in now; how it goes on |
| "Is there something we found here that the other build never had?" | the same the other way round | the ideas that carry over, their size at *that* build's row counts and cards, what a builder would need; start it if cards are idle and the owner's word covers that build |

## Numbers

| Something like | Do | The answer has |
|---|---|---|
| "Has it been benched? Then show me." | look for a formal bench of *this* build | yes or no first. If no: when it will be, and what is known meanwhile (which launch, which conditions, not a bench; no percentage gained is worked out from it). If yes: reading by length, first word on a long chat, writing by kind of text and length, several chats at once, watts |
| "What have we gained, and how do we compare with the best others have?" | own before and after under the same conditions; the best published result for the same model and number of cards, read at its source today | how much we gained **and** how we stand against the others in the first two sentences; then two small tables: ours (before, now, percent, measured how), theirs (whose, date, cards, conditions, link) and one sentence on what is not comparable. Never a claim of being first unless looked up. Never one of the owner's builds against another in public text |
| "Where is our cutoff?" | - | both readings: the hour the campaign ends, if one is set; and the rule for gains: shown in every lap beyond the noise goes in, however small, with no percentage; then how small a gain can be shown today |
| "If we know it is a little faster, why leave it out?" | agree if it is shown; change the rule if it said otherwise | the rule as it is now, and which of the ones left out come back in. Keep out only what is not shown (say what would show it), makes answers worse, or costs memory the owner has not given; say which of these it was. The last kind is their choice: put the gain beside the megabytes and ask |
| "Which cards read, are those the fast ones? Give them more power." | read the machine: board of each stage, memory clock, power limit. Do what was ordered if the order names it; otherwise it is the owner's gate | what was so, what is so now, seen on the machine; whether it survives a restart; that figures from before and after are two conditions |

## Go faster, go wider

| Something like | Do |
|---|---|
| "Optimize it." "Kernel by kernel." "Make it faster." "Deploy two builders on it." | **the first act is `upstream.py sweep`, by this session, never a brief** (`phases/01-upstream.md`). The answer, within the quarter of an hour, from what is read by then and with what is still being read: what others have for this model on these cards that this build lacks, the largest first, and that it goes in first; which ideas of our own are left for the builders, and when they start. The number of builders and their order stay as ordered; the first of them take in what others have |
| "Did you look at what others did?" "Take their optimizations first." | yes or no, and when, up to which commit. Then sweep, stop no test that is running, start no new idea of our own, and say per row: in, goes in now, or does not fit and why |
| "Do not only copy the others, improve on it." "Is that good code?" | `taking-over.md`: for each piece that was taken over, what was wrong in it, what fits us better, what is faster than its source and by how much. If nobody has looked yet: say so, and one builder, not the one who brought it in, does it now. Two or three examples in plain words, not the list |
| "Stop testing. Put a dozen agents on it, use every card." | the sweep, then stage 2 at once: no bench, no whole launch until everything is on. Ideas sorted, one builder each, the door set up, briefs out within the hour. Tell the names of the ideas that started and how many wait |
| "When one is finished, start the next." | a standing order: from now on without asking. Keep the list of waiting ideas longer than the number of free builders |
| "Look at every repository on that list." | put them all on the list of `upstream.py` and sweep; what is not on GitHub you open yourself. Answer per repository: new or not, what fits us, what it would save, licence. Count them: "61 of 65 read, four are gone" |
| "What is this person's trick? Does it work for our other build?" | read it at its source, with its licence. Two sentences on what it does and why it helps; what they measured, on what; then for the other build: applies or not, why, what it could save. Offer the builder |
| "Give an agent a card and let it do that for the other build." | `cards.py give`, a worktree from the *other* build's engine, a brief, its list for the delivery. Say which card and what the rule for success is |
| "Use at most N agents", "stronger ones", "cheaper ones" | a ceiling, not a target; note it in the state page |

## Decisions that are the owner's

| Something like | Do |
|---|---|
| "Ask me what you need to know about X, with recommendations." | all open questions about it **in one message**, three to six, in the form below. First read what is decided already: a question that a file answers is not asked. Then go on with everything that does not hang on them |
| a question that touches power, clocks, others' servers, money, publishing | the four gates in `SKILL.md`. An order that names the thing *is* the word |

Each question has four parts: what happened or is decided already, with its date; the choices; **behind every choice
its price** (money, minutes without a server, somebody woken at night, a risk to a card); and your advice with a
*because*:

> **2. Eight places for chats, or four longer ones?** On 3 May a file of 210,000 tokens had to be cut.
>
> - (a) eight of 128,000: nobody waits when several people write at once, long files are cut;
> - (b) four of 256,000: a long file fits in whole, a fifth person waits about a minute.
>
> *I would take (b), because the log never shows more than three people at once.*

- 400 words for the whole message, 60 for a question. Too long? Leave out what you would advise against anyway ("I
  would not buy anything for this"), and fold two questions that hang together into one.
- What only they can give besides (a name, a number) is one line at the end, each with your proposal ("the text to try
  it with: your longest one, unless you send another"). A second list of questions without advice spoils the first.
- What has one sensible answer and costs nothing is no question: one line that you do it, and why ("Today's settings
  go into a branch, so that one command brings them back").
- The last lines say how to answer and what silence means: "Write 1a 2b 3a. Where I hear nothing by Sunday noon I do
  what I advise, except 3, which costs money." A question whose advice hangs on something you cannot see says so; do
  not call "yes to all" enough when it is not.

## Several builds, new sessions

| Something like | Do |
|---|---|
| "Take over this build and finish it." | read its handover whole, check it against the machine, say in two sentences what you understood, go on to the end including the bench and the pages that were ordered; compiles, tests and helpers run on the machine that holds the cards; tell them when it is done on the way they named: one message, after the pushes were read back, with the result, the links and what was not checked |
| "Start a session that takes over the other build and plans everything that could be done there." | write the handover (`templates/HANDOVER.md`) with the orders in the owner's own words; the new session collects first: its own list, this build's list, the third's, then upstream; its builders get idle cards |
| "First finish this one; idle cards to the next; it waits while you bench; afterwards it gets all of them; then the third one." | `many-builds.md`: put the order into the settings, lend what is idle this minute and say how many cards that is, tell all sessions, repeat it back in three lines so that a misunderstanding shows now; say which session has to be opened (the last one too: it collects ideas from today), and what is not live yet |
| "The cards that nobody needs go to the others, right?" | "Yes", and lend them in the same minute |

## Publishing

| Something like | Do |
|---|---|
| "Push the best stable version to the repository we have; keep the old one somewhere in it." | look first: does the repository carry the new name already, how many followers would a rename keep? The old state becomes a branch **and** a tag with one line in the README; the history stays; the new version comes on top as a complete package (phase 10). Never a new repository when they said the old one |
| "Those are weights of our own: full model card, upload, description, links." | the upload with `templates/MODEL-CARD.template.md`: what it is, made from what and how, scores beside the original, how to run it, limits, licence, credits; the code's page and the weights' page link to each other; both read back after the upload |
| "One post for both builds." | the first build's figures, pictures and conditions are kept with its page now; the post is drafted when both are benched, in the owner's voice (`templates/POST.template.md`), and posted by the owner |
| "But first everything has to be in it." | publishing waits; note what is prepared and what each page still lacks; go on optimizing |
| "Improve this skill, put it on all machines, push it." | edit in a clone, tests, one privacy check and one reader who did not write it, push after the owner's word, then `install.sh --update` on every machine and `install.sh --check` to show that they are the same |
