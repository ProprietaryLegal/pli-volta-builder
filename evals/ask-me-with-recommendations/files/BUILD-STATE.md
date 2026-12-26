# BUILD-STATE: the four-card server for Example-Qwen

Updated 2026-04-03T15:40Z.
- Serves on port 8000 since 2026-03-30. Started by hand: `bash run/start.sh`. Two offices use it, 15 people, 8 to 19 o'clock on working days; a program sorts the day's letters from 23:30 to about 02:00.
- 4 x V100-SXM2-32GB, 200 W a card (the owner, 2026-04-01: "leave it at 200"). Heat limit 80 C.
- The hour from 22:00 to 23:00 is free for care (the owner, 2026-04-02).
- Nothing starts the server after a restart of the machine, and nobody is told when it stops.
- Chats up to 128,000 tokens. Four at a time; a fifth waits.
