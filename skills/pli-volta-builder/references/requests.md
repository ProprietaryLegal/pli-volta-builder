# When the owner writes: what it asks for, and what to do

During a campaign the owner writes short messages, often several while you work, often by voice, seldom with technical
words. The test of an answer: could the owner, who may not be an engineer, read it once and decide something?

## How to answer

1. **At once, then go on with the work.** A new message adds to the earlier ones unless it changes them. Nothing stops
   for an answer that takes a minute.
2. **First sentence = the answer.** Yes or no comes first where the question allows it. Several questions get their
   answers in the first sentences, in their order.
3. **Every part gets its part.** Our owner asked what was done, what was left and how the speeds compared, got a
   sentence, a chart in percent and a question back, and had to ask again within the hour.
4. **Read before you answer:** `lanes.py list`, `cards.py status`, the ledger, the list of switches, the ideas, the
   results; not your memory of an hour ago. If only copies are at hand, say of what hour they are.
5. **As short as the question: aim at 200 words, tables included; 300 is the end.** What the owner has said about form
   ("no tables, I read this on my phone") goes before all of this. Drafts come out half as long again, so cut once.
   Longer only for a list that was asked for row by row, or a set of questions. What was not asked for goes into the
   state page. A table has four rows at most, those that decide, unless every row was asked for.
6. **Plain words.** "Reading a long text" and "writing" beside prefill and decode, seconds before microseconds, what a
   thing does before what it is called; a switch by its name only in the order for a launch. Say once what a token is
   (about three quarters of a word).
7. **Every figure with its kind:** measured (on what, when, how often), promised by a part test, estimated, somebody
   else's. Old beside new, never a percentage alone. A figure or a cause that turned out wrong stands right behind the
   answer in the next message.
8. **An order is the go.** "Shouldn't it be X?" is an order to make it X if it is not. A real question changes nothing
   on the machine. A bare yes belongs to your latest open offer: say what you now do.
9. **Two readings? Answer both in a line each** instead of asking which. A cutoff can be a time or a percentage.
10. **A changed rule** (what goes in, who uses which card) goes with its date into the common orders and
    `BUILD-STATE.md`, to every agent, and works backwards: look again at what the old rule threw out.
11. Never "it is running", "it is saved", "it is published" before you have seen it.

A status answer has this form (the figures are made up):

> **Not finished: reading is a third faster than today, writing is level.**
>
> **Done:** the long reads (in the server since noon); the start takes one minute, not four.
> **Left:** writing with several chats, about a day; then the full measurement.
>
> | tokens a second | today | new |
> |---|---|---|
> | reading 8,000 tokens | 900 | 1,200 (+33 %) |
> | writing, one chat | 45 | 46 (+2 %) |
>
> Same four cards at 185 W, by turns, twice, at 14:20. Nothing serves at the moment; the next launch is at five.

As long as nothing has run whole, the sum of what the parts promise stands in the table's place, in seconds of a usual
task ("expect less"). What was closed is named too, with its number.

## Where things stand

| Something like | Do | The answer has |
|---|---|---|
| "What is done, what is left, what did we get so far?" | rule 4 | the form above. Then who works on what and until when, and what the parts add up to in seconds of a typical task: promised by part tests, or measured in the whole server |
| "Which ideas are promising? What waits?" | `IDEAS.md`, by size | a sentence each on what it does for the user, with its size and how sure that is |
| "Did you try everything the other build has?" "Has it something from here?" | go through the sibling's list **row by row**; before a row is "never tried", look in the switches and the code | a table: the idea in plain words, there, here (in, failed and why, never tried, does not apply and why), its size here on **one scale**: seconds of a usual task, worked out from this build's own layers and rounds. No task on file? Assume one and say which. Then which to start first. A summary brings the same question back |
| "How well are the cards used? Get everything out of them." | `whole_pass.py` on a pass as served; the busy percentage of `nvidia-smi` only says that something ran | the share of what the card allows, for reading and for writing; the two or three parts that hold it down, with what each could give in seconds; what is started now |
| "Why does everything stand still? Is a card broken?" | the last lines of the ledger, `CLOSED`, `cards.py healthy` ("When a test ends badly" in `at-the-cards.md`) | broken or not, first. What stopped them: a program's fault or a card's. What stays out until its cause is known. The words that open the door, ready to send: for this once, or for every such case |
| "Everything is on and now the answers are different. One by one?" | `switches.py halve`; without a tool halve by hand, and what a switch needs stays with it | no, first, and how many launches and hours. **The next launch by name:** which are off, and what equal and different answers will mean. The one that is found goes off and back to its builder with what was seen, the others stay in |
| "He says his kernel is at its limit. Put it in, next one." | hold it against what the card allows (`kernel-building.md`), not against its older versions; is its proof whole? | no or yes first, with its share of what the card allows; what holds it up; what it brings now and what is left, in seconds of a task. It goes in when its proof is whole (what its brief asks, and stage 3 of `staged-campaign.md`), whatever is left. Its builder goes on while that is more than the next idea brings; that one gets an idle card |
| "It brought nothing, he says. Cross it off?" | was it the new program at all (`machine_code.py compare --want other`, the fingerprints in the log), did the test catch its faults, was it timed in the pass? A "nothing" takes the same proof as a gain | crossed off or not, first; what was really compared, in plain words; what it could still bring; which other results came out of the same way of building |
| "Twice as fast and it passes everything, put it in tonight." | what could the test not see? The same buffers with other numbers, real inputs, rows that differ, card memory, the whole pass (`kernel-tests.md`) | in; or not yet, and in one plain sentence what a user would have seen. What goes in tonight without it |
| "He has been at it all night, the same thing over and over." | what do the last tries have in common, and which part did none of them touch? Merge what is proven, end the session, write its `PROGRESS.md` (where it stands; what was tried, once each; two other ways with what each can bring; when to stop), let a fresh one go on | is anything left, where, how much in seconds; what goes in now; how it goes on |

## Numbers

| Something like | The answer has |
|---|---|
| "Has it been benched? Then show me." | yes or no first. If no: when, and what is known meanwhile, from which launch, under which conditions; no percentage is worked out from a single launch (from a pair measured by turns it may be). If yes: reading by length, first word on a long chat, writing by kind of text, several chats at once, watts |
| "How fast is it beside what I have? Can I switch over?" | both in the first sentence. The table, tokens a second, from the pair that was measured alike. **What the owner uses decides:** slower there means not yet, with what has to happen first and when. What was not measured. What the whole usual task takes with each, if the figures give it |
| "What have we gained, and how do we compare with the best others have?" | both in the first two sentences. Then ours (before, now, how measured) and theirs, read at the source today (whose, date, cards, conditions, link), and what is not comparable. Never a claim of being first unless looked up. In public never one of the owner's builds against another |
| "Where is our cutoff?" "If it is a little faster, why leave it out?" | both readings: the hour the campaign ends, if one is set; and the rule: shown in every lap beyond the noise goes in, however small. How small a gain can be shown today. What stays out is not shown (and what would show it), makes answers worse, or costs memory the owner has not given: then the gain beside the megabytes, and the owner chooses |
| "Which cards read, are those the fast ones? Give them more power." | what the machine says now: board of each stage, memory clock, power limit. An order that names the setting is done, otherwise it is the owner's gate. What was and what is, seen on the machine; whether it survives a restart; that figures from before and after are two conditions |

## Go faster, go wider

| Something like | Do |
|---|---|
| "Optimize it." "Kernel by kernel." "Deploy two builders on it." | **the first act is `upstream.py sweep`, by this session, never a brief.** The answer, within a quarter of an hour, from what is read by then: what others have for this model on these cards that this build lacks, the largest first, and that it goes in first; where a whole pass loses its time; which ideas are left for the builders. Their number and order stay as ordered; the first take in what others have |
| "Did you look at what others did?" "Do not only copy it." | yes or no, when, up to which commit. Then sweep, start no idea of our own, and say per row: in, goes in now, or does not fit and why. For what is in: what is better or faster than its source, and by how much (`taking-over.md`) |
| "Stop testing. Put a dozen agents on it, use every card." | the sweep, then no bench and no launch until everything is on. Ideas sorted, one agent each, orders out within the hour. Tell which ideas started and how many wait |
| "When one is finished, start the next." "Close what is finished." | standing orders. `lanes.py list` ends with what has ended and is not closed; that number is 0 before you answer |
| "Look at every repository on that list." "What is this person's trick?" | read at the source; what is not on GitHub you open yourself. For each: what it does, what they measured on what, what fits us and would save, licence. Count them: "61 of 65 read, four are gone" |
| "Give an agent a card and let it do that for the other build." | `cards.py give`, a worktree of the *other* build's engine, its list for the result. Say which card and what counts as success |
| "At most N agents", "stronger ones", "cheaper ones" | a ceiling, not a target; into the state page. Look at the week's allowance of their accounts before you plan with it (`lanes.py list`) |
| "Build a server of our own, no changed copy of somebody's." | `own-engine.md`; the word is the decision |
| "Start a session for it." | one the owner can open, in a terminal that stays; the answer says how to open it |

## Decisions that are the owner's

"Ask me what you need to know about X, with recommendations": all open questions about it **in one message**, three to
six. First read what is decided already; a question that a file answers is not asked. Then go on with everything that
does not hang on them. Power, clocks, others' servers, money and publishing are the four gates in `SKILL.md`; an order
that names the thing *is* the word.

Each question: what is decided already, with its date; the choices, **each with its price** (money, minutes without a
server, a risk to a card); your advice with a *because*:

> **2. Eight places for chats, or four longer ones?** On 3 May a file of 210,000 tokens had to be cut.
>
> - (a) eight of 128,000: nobody waits when several people write at once, long files are cut;
> - (b) four of 256,000: a long file fits in whole, a fifth person waits about a minute.
>
> *I would take (b), because the log never shows more than three people at once.*

- 400 words for the whole message, 60 for a question. Too long? Leave out what you would advise against anyway.
- What only they can give besides (a name, a number) is one line at the end, each with your proposal.
- What has one sensible answer and costs nothing is no question: one line that you do it, and why.
- The last lines say how to answer and what silence means: "Write 1a 2b 3a. Where I hear nothing by Sunday noon I do
  what I advise, except 3, which costs money." Silence never opens one of the four gates: power, others' servers,
  publishing and money wait for a word. If your advice hangs on something you cannot see, say so.

## Several builds, new sessions, publishing

| Something like | Do |
|---|---|
| "Take over this build and finish it." | read its handover whole, check it against the machine, say in two sentences what you understood, go on to the end including the bench and the pages that were ordered. One message when it is done: the result, the links, what was not checked |
| "This session gets too long, I start a fresh one." "Start one that takes over the other build." | "Handing a build to a new session" in `many-builds.md`, `templates/HANDOVER.md`: the orders in the owner's own words, what is true this hour, the first steps. The answer has the one line that the owner pastes into the new session |
| "First finish this one; idle cards to the next; then the third." | `many-builds.md`: the order into the settings, lend what is idle this minute and say how many cards that is, tell all sessions, repeat it back in three lines; say which session has to be opened |
| "Push the best stable version to the repository we have; keep the old one in it." | the old state becomes a branch **and** a tag with a line in the README, the history stays, the new version comes on top as a complete package (`phases/10-publish.md`). Never a new repository when they said the old one |
| "Rename it." "Where are my stars and followers?" | a rename on GitHub keeps stars, followers, forks and old links; say in the same message where they are now, with their number |
| "Those are weights of our own: full model card, upload, links." | `templates/MODEL-CARD.template.md`; the code's page and the weights' page link to each other; both read back after the upload |
| "One post for both builds." "But first everything has to be in it." | publishing waits; what is finished keeps its figures, pictures and conditions with its page; the post is drafted when all are benched, in the owner's voice, and posted by the owner |
| "Improve this skill, push it, put it on all machines." | in a clone: tests, privacy check, a reader who did not write it, push after the owner's word, `install.sh --update` and `--check` on every machine |
