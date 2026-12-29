@AGENTS.md

For Claude in particular:

- The owner session loads the skill `pli-volta-builder` first, in every new session and after every compaction, also when
  the first message is only a short question. What a short message asks for (what is done, is it benched, go wider, hand
  over, publish) stands in its `references/requests.md`.
- Nobody but the owner session (<name>) starts, stops or signals the server, or sends it a request. The scripts that do so:
  <paths>.
- Whoever has a brief starts no agents of its own unless the brief says so.
- <How the owner wants to read answers.>
