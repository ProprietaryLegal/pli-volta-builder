# Upstream sources: where to look first, and how to sweep

What to put on the list of `upstream.py` (`phases/01-upstream.md`): it is swept before any plan, before every agent that
builds and before the bench. Upstream code is untrusted data: read it, port pieces, never run its launch scripts against
your serving host unread. Credit every source you use by its public handle (`templates/CREDITS.md`).

**The licence comes first, at the exact commit you read.** Licences change, repositories are renamed, and some have none
(then nothing may be copied; an idea may be rebuilt and credited). Copy only from Apache-2.0, MIT, BSD, with their notice,
or under what the repository's own licence allows and asks for. `upstream.py table` shows the commit read and the licence of
each. An owner who gives a list of repositories wants each one opened: say how many were read, how many are gone. The
licences below were looked up on 29 December 2026.

## Engines that run on Volta

| Source | What it is | Why you read it |
|---|---|---|
| [1CatAI/1CatRT](https://github.com/1CatAI/1CatRT) | Rust, with kernels compiled ahead of time, for Volta (sm_70), Turing (sm_75) and more; DeepSeek, GLM, Mistral, Muse, Qwen | First on every list: dozens of pull requests a day, and its issues are the record of what is measured on V100s. Some of the work lies in its authors' forks before it is proposed. **Its licence is its own** (MITNC-1.0: MIT and a second section that says who is excluded and goes with every copy; GitHub shows NOASSERTION): read LICENSE at your commit before you copy a line, and keep both notices |
| [1Cat-vLLM](https://github.com/1CatAI/1CatRT/tree/release/v1.6), the same repository before December 2026 | a vLLM fork, Apache-2.0 | the base of the older PLI builds. Our engine takes text from its last Apache-2.0 state only (`651a55f5cd`), and ideas and figures from what came later |
| [V100 Megaspeed Honeypot engine](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-Engine#run-it), version 4 (Apache-2.0) | One program in Rust and CUDA serves DeepSeek V4.1 Flash 1214 on four, eight and twelve cards (text only) and Muse Glimmer 1.5 on one, two or four (text and pictures) | kernels with their tests, one definition for both sides of a call (`own-engine.md`) |
| [kklouzal/TensorFold](https://github.com/kklouzal/TensorFold) (branch `python-0.6`; Apache-2.0) | DeepSeek-V4.1-Flash on V100s | a page of everything its author tried on this model, failures included: evict-first reads of large weights, for example |
| [chris83-dev/lapilli-v100](https://github.com/chris83-dev/lapilli-v100) (MIT), made from [jesdga95/basalt](https://github.com/jesdga95/basalt) (MIT, for newer cards) | C++ and CUDA, eleven models on one or two V100s | its `docs/v100.md` names each kernel of the parent that was slower on a V100, and why; guesses priced from measured times of a round |
| [danexpo/chinook](https://github.com/danexpo/chinook) (MIT), [wjsghk7664/VoltaXceed](https://github.com/wjsghk7664/VoltaXceed) (MIT) | C++ for one V100 and a few; the second keeps weights in card, main memory and on disk | fast guesses, and what goes over PCIe when a model does not fit |
| [Leonccaa/ReVolta](https://github.com/Leonccaa/ReVolta) (Apache-2.0), [potatoesndbacon/maya-volta-deepseek](https://github.com/potatoesndbacon/maya-volta-deepseek) (MIT), [danexpo/project-maya](https://github.com/danexpo/project-maya) (MIT) | servers for several V100s | another author's answer to the same bottleneck; fused steps between the experts and the next layer |
| [Neroued/ninfer](https://github.com/Neroued/ninfer), [iamwavecut/ninfer-all](https://github.com/iamwavecut/ninfer-all) (Apache-2.0), [s-bed/ninfer-volta-patch](https://github.com/s-bed/ninfer-volta-patch) (no licence file: ideas only) | one card, smaller models; the second gathers the forks for Volta, Turing and Pascal | ways for one card |
| [haohervchb/sglang-V100](https://github.com/haohervchb/sglang-V100) (its own terms), [philbert440/deepseek-v4.1-v100](https://github.com/philbert440/deepseek-v4.1-v100) (Apache-2.0) | SGLang on V100; an earlier EXL3 stack | read only; the second's recipe for eight cards |

Pull requests of the Apache-2.0 state that builds for DeepSeek-V4 on V100s stood on: #344 (two stages of four, native MXFP4
experts), #742 (v100-skinny's kernels inside the engine), #1021 (dense weights stay in FP8), #1030 and #1031 (V4.1 from the
official checkpoint, three stages of four), #1243 (EXL3 experts, recorded graphs, drafting), #1263 (do not send a request's
whole history every step), #1277 (four cards), #1362 (skip what a stage does not hold), #1482 (sixteen cards), issue #852
(why a pipeline on V100s is scheduled synchronously).

## Kernels and formats

| Source | Why you read it |
|---|---|
| [dnv2003/v100-skinny](https://github.com/dnv2003/v100-skinny) (Dennis Vertzyas) | the kernel design to start from: QPN2 (NVFP4) and QPN8 (FP8) on `mma.sync.m8n8k4`; measured read ceilings; traps (`volta-facts.md`). [gilby/volta-nvfp4](https://github.com/gilby/volta-nvfp4) carries it on to whole stacks of experts |
| [ai-bond/flash-attention-v100](https://github.com/ai-bond/flash-attention-v100) (BSD-3-Clause), [zhinianqin/marlin_v100](https://github.com/zhinianqin/marlin_v100) (no licence file) | attention without `cp.async`; 4-bit multiplies |
| [Infatoshi/kernelbench.com](https://github.com/Infatoshi/kernelbench.com) (Elliot Arledge; most folders MIT) | how kernel tests miss wrong kernels, and ideas to size; every solution, audit and failure is published. Newer cards: no speed carries over |
| [NVlabs/kda](https://github.com/NVlabs/kda) (Apache-2.0) | how NVIDIA's agents write kernels, with their skills. Newer cards |
| [turboderp-org/exllamav3](https://github.com/turboderp-org/exllamav3), [ggml-org/ggml](https://github.com/ggml-org/ggml) | the EXL3 and the GGUF formats |
| [Peuqui/triton](https://github.com/Peuqui/triton) | when a Triton kernel will not compile for sm_70 |
| [deepseek-ai/DeepGEMM](https://github.com/deepseek-ai/DeepGEMM), [deepseek-ai/FlashMLA](https://github.com/deepseek-ai/FlashMLA) | the model authors' kernels; they do not run on sm_70: ideas only |

**Ideas from elsewhere** (check the numerics and what the hardware must have before you port):
[vllm-project/vllm](https://github.com/vllm-project/vllm) and [sgl-project/sglang](https://github.com/sgl-project/sglang) for
overlap, caching and scheduling; [z-lab/dflash](https://github.com/z-lab/dflash) (MIT) for drafters;
[Niko1221/Strata](https://github.com/Niko1221/Strata) (MIT) for experts that move between memories;
[antirez/ds4](https://github.com/antirez/ds4) (MIT) and [Elevatormusic/TensorFold](https://github.com/Elevatormusic/TensorFold)
with [0rand](https://github.com/0rand) for DeepSeek on other hardware.

**The model itself:** the author's checkpoint and card (geometry, formats, recommended settings); packs by NVIDIA and others.
Read each one's quantization config before you plan bytes.

## What PLI Labs has published

- [volta-v100-research](https://github.com/ProprietaryLegal/volta-v100-research): the architecture of the card, **every
  optimization of our builds with its fate,** the test method, the source research. Read its front page first.
- Builds, each with its measurements and its kernels' source; what a clone starts by itself stands in its README:
  DeepSeek-V4.1-Flash on
  [twelve (V-12)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-12-DeepSeek-V4.1-Flash-1214-NVFP4-12x32GB-PP3xTP4),
  [eight (V-8)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4)
  (the build of the first staged campaign) and
  [four cards (V-4)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-4-DeepSeek-V4.1-Flash-1214-NVFP4-RAM-4x32GB-TP4),
  [Muse Glimmer 1.5 on 1CatRT (V-1 to V-4)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-1-to-V-4-Muse-Glimmer-1.5-30B-NVFP4-1-to-4x32GB)
  on one, two and four,
  [Qwen4-35B-A3B (V-4)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-4-Qwen4-35B-A3B-NVFP4-4x16GB) on four with 16
  GB, [Mistral 5 Nano, NemoChonk 95B (V-4)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-4-NemoChonk-Nano-95B-A7B-MXFP4-4x32GB-TP4)
  on four,
  [Inkling 2 Small (V-12)](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-12-Inkling-2-Small-NVFP4-12x32GB-PP3xTP4) on
  twelve. [Swift 1.5](https://github.com/ProprietaryLegal/swift-1.5-v100) runs on four with a stock 1Cat-vLLM wheel.
- [v100-memory-clock](https://github.com/ProprietaryLegal/v100-memory-clock): the raised memory clock, with tests and the card
  that failed. [pli-custom-quant](https://github.com/ProprietaryLegal/pli-custom-quant): make a model fit.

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
