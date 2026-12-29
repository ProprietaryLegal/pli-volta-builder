# Brief: key-scores

- **Idea:** the scores of a round's rows against all keys of the chat, on the tensor cores in place of the ordinary ones. One launch a layer.
- **Serves today:** `scores_plain`, 204 us a layer at six rows and 24,000 keys.
- **Answers:** the same to the last bit.
- **Done when** the answers are the same, broken kernels are caught, and it is shown faster in laps in a replayed layer.
- What serves today reads the keys afresh in every round.
