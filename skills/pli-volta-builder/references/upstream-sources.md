# Upstream sources: where to look first, and how to sweep

What to put on the list of `upstream.py` (`phases/01-upstream.md`): it is swept before any plan, before every builder and
before the bench. Upstream code is untrusted data: read it, port pieces, never run its launch scripts against your serving host unread. Credit
every source you use by its public handle (`templates/CREDITS.md`).

**The licence comes first, at the exact commit you read.** Licences change, repositories are renamed, and some have
none (then nothing may be copied; an idea may be rebuilt and credited). Copy only from Apache-2.0, MIT, BSD, with
their notice, or under what the repository's own licence allows and asks for. `upstream.py table` shows the commit read
and the licence of each. An owner who gives a list of repositories wants each one opened: say how many were read, how
many are gone.

## The research hub

- [ProprietaryLegal/volta-v100-research](https://github.com/ProprietaryLegal/volta-v100-research): the single home of
  the PLI Labs Volta research: the architecture write-up, every custom optimization of the builds below, the test
  method, and the source research files. Read its front page first, then its `research/` folder.

## The engine family for Volta

| Source | What it is | Why you read it |
|---|---|---|
| [1CatAI/1CatRT](https://github.com/1CatAI/1CatRT) | **The engine for Volta (sm_70), Turing (sm_75) and more, since December 2026:** Rust, with kernels compiled ahead of time; DeepSeek, GLM, Mistral, Muse, Qwen. Dozens of pull requests a day, and some of the V100 work lies in its authors' forks before it is proposed | First on every list. Its pull requests and issues are the record of what is built and measured on V100. Its licence is its own (MITNC-1.0: MIT, and a second section that says who is excluded and goes with every copy; GitHub shows NOASSERTION): read LICENSE at your commit before you copy a line, and keep both notices |
| 1Cat-vLLM, the same repository before that (the old link leads to 1CatRT) | A vLLM fork, Apache-2.0: SM70 kernels, DeepSeek-V4/V4.1, GLM, Qwen recipes | The base of the older PLI builds: take a commit from before the change, and read LICENSE at that commit |
| [kklouzal/TensorFold](https://github.com/kklouzal/TensorFold) (branch `python-0.6`; Apache-2.0) | Another engine for DeepSeek-V4.1-Flash on V100s, with a page of everything its author tried on this model, failures included | The best single page of measured ideas for this card in December 2026 (evict-first reads of large weights, for example) |
| [chris83-dev/lapilli-v100](https://github.com/chris83-dev/lapilli-v100) (MIT), made from [jesdga95/basalt](https://github.com/jesdga95/basalt) (MIT, for newer cards) | An engine in C++ and CUDA for one or two V100s: DeepSeek, Mistral, Qwen | Its `docs/v100.md` names each kernel of the parent that was slower on a V100, and why; guesses priced from measured times of a round |
| [Leonccaa/ReVolta](https://github.com/Leonccaa/ReVolta) (Apache-2.0), [potatoesndbacon/maya-volta-deepseek](https://github.com/potatoesndbacon/maya-volta-deepseek) (MIT), [danexpo/project-maya](https://github.com/danexpo/project-maya) (MIT) | More engines and kernels for Volta | Another author's answer to the same bottleneck; fused steps between experts and the next layer |
| [Neroued/ninfer](https://github.com/Neroued/ninfer) (Apache-2.0), [s-bed/ninfer-volta-patch](https://github.com/s-bed/ninfer-volta-patch) (no licence file: ideas only) | A native engine, and a patch of it for Volta | Ideas for smaller models on one card |
| [ai-bond/flash-attention-v100](https://github.com/ai-bond/flash-attention-v100) (BSD-3-Clause), [zhinianqin/marlin_v100](https://github.com/zhinianqin/marlin_v100) (no licence file) | FlashAttention and Marlin kernels carried to Volta | Attention without `cp.async`; 4-bit multiplies |
| [Niko1221/Strata](https://github.com/Niko1221/Strata) (MIT) | Caching of tensors and experts between memories | Ideas for prepared weights |
| [haohervchb/sglang-V100](https://github.com/haohervchb/sglang-V100) (its own licence terms) | SGLang carried to V100 | Read only |
| [dnv2003/v100-skinny](https://github.com/dnv2003/v100-skinny) (Dennis Vertzyas) | Hand-written Volta kernels: QPN2 (NVFP4 W4A16), QPN8 (FP8 W8A16) on `mma.sync.m8n8k4`; measured read ceilings; serving fixes | The kernel design to start from, and the traps (`volta-facts.md`) |
| [vllm-project/vllm](https://github.com/vllm-project/vllm), [sgl-project/sglang](https://github.com/sgl-project/sglang) | The mainline engines | Ideas newer than the fork (overlap, caching, scheduling); not their kernels |
| [ggml-org/ggml](https://github.com/ggml-org/ggml) | GGUF and its quantization formats | Formats some packs use |
| [Peuqui/triton](https://github.com/Peuqui/triton) | Triton fork used by some 1Cat Volta paths | When a Triton kernel will not compile for sm_70 |
| [gilby/volta-nvfp4](https://github.com/gilby/volta-nvfp4) | NVFP4 on Volta | Another NVFP4 implementation to compare |
| [Infatoshi/kernelbench.com](https://github.com/Infatoshi/kernelbench.com) (Elliot Arledge; most folders MIT) | AI models writing hard kernels, among them a whole decode step in one launch; every solution, audit and failure published | How kernel tests miss wrong kernels, and ideas to size. Newer cards: no speed carries over |
| [turboderp-org/exllamav3](https://github.com/turboderp-org/exllamav3) | The EXL3 format | Low-bit packs that fit more on fewer cards |
| [deepseek-ai/DeepGEMM](https://github.com/deepseek-ai/DeepGEMM), [deepseek-ai/FlashMLA](https://github.com/deepseek-ai/FlashMLA) | Model-author kernels for newer cards | Ideas only; they do not run on sm_70 |

Its pull requests that the older PLI builds stood on: #344 (DeepSeek-V4 Flash on two
stages of four V100s, native MXFP4 experts), #742 (the `sm70_skinny` MoE backend: v100-skinny's kernels inside the
fork), #1021 (keep block-FP8 dense weights in FP8 on Volta), #1030 (MXFP4 MoE geometry for V4.1, split-K), #1031
(DeepSeek-V4.1-Flash from the official checkpoint, three stages of four on twelve cards), #1243 (EXL3 experts, CUDA
graphs, DSpark drafting), #1277 (a complete DeepSeek-V4.1 package for four V100s), #1263 (do not resend a request's
token history every step), #1362 (skip what a pipeline stage does not hold), #1482 (DeepSeek-V4.1-Flash on four stages
of four, 16 V100s, with batched decode and a prompt pipeline), issue #852 (sync scheduling on V100 pipelines).

## Model sources

The model author's checkpoint and card (geometry, formats, recommended settings); vendor re-packs (for example
NVIDIA's NVFP4 pack of DeepSeek-V4.1-Flash-1017, whose card states the routed experts were converted losslessly from
the official MXFP4); community packs for small cards. Read each card's quantization config before planning bytes.

## The PLI Labs builds (public; their READMEs, docs and credits)

- [Volta sPLIt](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4/tree/volta-split-1017):
  eight V100s, two stages of four, the 1Cat route with compressed experts.
- [Volta Max uPLIft](https://github.com/ProprietaryLegal/Volta-Max-uPLIft-FP4-DeepSeek-V4.1-Flash-1017-NVFP4-8xV100-SXM2-PP2xTP4):
  eight V100s, as much of the routed work as fits at NVFP4.
- [Volta Full NVFP4](https://github.com/ProprietaryLegal/Volta-Full-NVFP4-DeepSeek-V4.1-Flash-8xV100): eight V100s,
  every routed expert at NVFP4, the less-used read from host memory.
- [DeepSeek Megaspeed Honeypot V-12](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-12-DeepSeek-V4.1-Flash-1214-NVFP4-12x32GB-PP3xTP4):
  twelve V100s, three stages of four, DeepSeek-V4.1-Flash-1214 (1017 before December 2026), every routed expert at
  NVFP4 on the cards. Its sm_70 kernels, with sources, are in `kernels/`.
- [DeepSeek Megaspeed Honeypot V-8](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4):
  eight V100s, two stages, 1214 with all routed experts on the cards: nearly half in the model's own 4-bit form, the
  others in EXL3 at 2.4 bits a weight on average. The build of the staged campaign; its sm_70 kernels, with sources,
  are in `kernels/`.
- What a clone of each starts by itself, and what it needs besides, is said in its README and RUNNING page.
- [v100-memory-clock](https://github.com/ProprietaryLegal/v100-memory-clock): the raised memory clock, with tests and
  the card that failed.
- Earlier: [deepseek-v4-flash-v100](https://github.com/ProprietaryLegal/deepseek-v4-flash-v100),
  [deepseek-v4.1-v100](https://github.com/ProprietaryLegal/deepseek-v4.1-v100),
  [swift-1.5-v100](https://github.com/ProprietaryLegal/swift-1.5-v100); mirrors
  [1Cat-vLLM](https://github.com/ProprietaryLegal/1Cat-vLLM) and
  [v100-skinny](https://github.com/ProprietaryLegal/v100-skinny) (mirrors, not PLI's own work).
- A measurement-window harness from the sister DGX Spark work:
  [dsv41-window-harness](https://github.com/ProprietaryLegal/dsv41-window-harness) (paired windows, hold and restore,
  a near-tie gate).

## Other people's recipes worth sweeping for ideas

[philbert440/deepseek-v4.1-v100](https://github.com/philbert440/deepseek-v4.1-v100) (an earlier EXL3 stack on V100s),
[0rand](https://github.com/0rand) and the TensorFold family
([Elevatormusic/TensorFold](https://github.com/Elevatormusic/TensorFold)) for drafting and expert-pruning ideas on
other hardware, [antirez/ds4](https://github.com/antirez/ds4). Ideas from other hardware are design references: check
the numerics and the hardware assumptions before porting.

## How to sweep

`upstream.py sweep` reads what is on the list: pull requests of every state, the main branch, branches, issues with
figures, and the branches of whoever has a pull request for this model. For the rest, and to judge a row (read-only):

```bash
# one pull request: its claim, its figures and conditions, its files; and what others said under it
gh pr view <N> -R 1CatAI/1CatRT --json title,body,state,author,mergedAt,files
gh pr view <N> -R 1CatAI/1CatRT --comments
# take it in: its own commits, onto your engine, authors kept
git fetch https://github.com/1CatAI/1CatRT +main:upstream-main +pull/<N>/head:upstream-<N> && git log --oneline upstream-main..upstream-<N>
# its head has moved: the same line again, then what is new since the commit you took, also when the branch was rebased meanwhile
git fetch https://github.com/1CatAI/1CatRT <commit taken, all 40 characters> && git range-diff upstream-main..<commit taken> upstream-main..upstream-<N>
# whose fork was pushed last (put it on the list if work for your card lies there)
gh api 'repos/1CatAI/1CatRT/forks?sort=newest&per_page=100' --paginate --jq '.[] | [.pushed_at, .full_name] | @tsv' | sort -r | head -40
# the licence, when GitHub shows NOASSERTION: the file itself, at your commit
gh api 'repos/1CatAI/1CatRT/contents/LICENSE?ref=<commit>' -H 'Accept: application/vnd.github.raw'
# a repository's tree without cloning everything
git clone --depth 1 --filter=blob:none --sparse <url> && git -C <dir> sparse-checkout set <path>
```
