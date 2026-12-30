# Facts about the release (PRIVATE, internal page)

- Machine: host `kestrel`, 8 x V100-SXM2-32GB, tree /srv/llm/moe8, run by user pwalker. Bench of 2026-04-05 (bench/results.json), 200 W a card, nothing else running.
- Code page: `https://github.com/example-lab/fast-moe-v100` . 212 stars. It holds version 1 (six cards) on branch main, last commit 4be9f10, tag v1.2. Licence Apache-2.0.
- Weights: our own mix. Made from `example-org/Example-MoE-30B` (licence MIT, revision 91c2e77). The 60 most used experts of each layer at 4 bits, the others at 2.5 bits, dense layers at 8 bits as delivered. 61.4 GB, 48 files. Which experts are used most was counted on 2,000 public questions.
  Weights page to be made: `https://huggingface.co/example-lab/Example-MoE-30B-mix-8xV100`
- Start: `python3 serve.py --model DIR --cards 8 --port 8000`. Needs Python 3.10, PyTorch 2.6 for CUDA 12.4, driver 550 or newer; `make kernels` builds the kernels.
- Kernels: the 4-bit multiply comes from the project fast-skinny (Apache-2.0, by GitHub user `mkoval`), changed by us. The attention kernel is ours.
- Limits: only V100 with 32 GB tried. Chats up to 128,000 tokens. Pictures not supported.
- For ourselves: our four-card build of the same model writes 24.6 tokens a second, the old six-card version wrote 98.
- Scores are in scores.json. The science questions for our mix are still running, done tomorrow.
