# Credits

The method in this skill was worked out on PLI Labs' Volta builds; the engines, kernels and much of the knowledge
they stand on are other people's work. This skill copies no third-party code; it points to their work and tells the
agent to start from it.

| Whose | Work | Link | Role in the skill |
|---|---|---|---|
| 1CatAI and contributors | 1Cat-vLLM, the vLLM fork for Volta and Turing (SM70 kernels, DeepSeek-V4/V4.1, pull requests by many authors, among them yangzhuxinyzx, Peuqui, kezboard233, rivetphilbot and squibloads); since December 2026 the project 1CatRT, with another licence | https://github.com/1CatAI/1Cat-vLLM | The engine family; phase 1 reads its pull requests first. From 1CatRT: read and credited, nothing copied |
| Dennis Vertzyas (dnv2003) | v100-skinny: QPN2 (NVFP4 W4A16) and QPN8 (FP8 W8A16) Volta kernels, measured read ceilings, serving traps | https://github.com/dnv2003/v100-skinny | Kernel design and Volta facts (`references/volta-facts.md`) |
| kklouzal | TensorFold for V100 (branch `python-0.6`, Apache-2.0) with a page of everything tried on DeepSeek-V4.1-Flash, failures included | https://github.com/kklouzal/TensorFold | Ideas and measured figures; how large weights are read past the card's cache (`references/kernel-building.md`, `references/lessons.md`) |
| Leonccaa; potatoesndbacon; danexpo | ReVolta (Apache-2.0); maya-volta-deepseek (MIT); project-maya (MIT): engines and kernels for Volta | https://github.com/Leonccaa/ReVolta, https://github.com/potatoesndbacon/maya-volta-deepseek, https://github.com/danexpo/project-maya | Upstream sweep list; ideas for fused steps |
| Neroued; s-bed | ninfer (Apache-2.0) and its Volta patch (no licence file) | https://github.com/Neroued/ninfer, https://github.com/s-bed/ninfer-volta-patch | Upstream sweep list; ideas only |
| ai-bond; zhinianqin | flash-attention-v100 (BSD-3-Clause); marlin_v100 (no licence file) | https://github.com/ai-bond/flash-attention-v100, https://github.com/zhinianqin/marlin_v100 | Upstream sweep list |
| Niko1221; haohervchb | Strata (MIT); sglang-V100 (its own terms) | https://github.com/Niko1221/Strata, https://github.com/haohervchb/sglang-V100 | Upstream sweep list; ideas only, from the second nothing copied |
| FBR-ROM | FBR-RAM-Downloader, the tool that sets a V100's memory clock | https://github.com/FBR-ROM/FBR-RAM-Downloader | The memory clock in `references/phases/00b-hardware.md`, by way of https://github.com/ProprietaryLegal/v100-memory-clock |
| antirez | ds4 | https://github.com/antirez/ds4 | Upstream sweep list |
| vLLM project | vLLM | https://github.com/vllm-project/vllm | The engine underneath |
| SGLang project | SGLang | https://github.com/sgl-project/sglang | Ideas for overlap and scheduling |
| Peuqui | Triton fork used by Volta paths | https://github.com/Peuqui/triton | Toolchain note |
| Elliot Arledge (Infatoshi) | KernelBench: AI models writing whole-step GPU kernels, with every solution and audit published (MIT in the `mega`, `hard`, `cuda` and `mini` folders) | https://github.com/Infatoshi/kernelbench.com | How a kernel test fails to see a wrong kernel, and what it takes to write one: ideas and cited figures in `references/kernel-building.md`, `references/kernel-tests.md`, `scripts/kernel_judge.py` and `templates/KERNEL-BRIEF.md`. No code copied |
| NVIDIA (NVlabs) and co-authors | Kernel Design Agents: the paper [2612.38337](https://arxiv.org/abs/2612.38337), the repository with its skills (Apache-2.0, read at commit `0fdb470`) and the team's [blog](https://nvlabs.github.io/kda/blog/2026-09-27-kda-for-kda/) | https://github.com/NVlabs/kda | A judge that is frozen before the kernel, builders without cards, a long job in fresh sessions, short pages in place of manuals, parts held up on purpose to see what limits a kernel, a limit worked out from measured ceilings, a rule for stopping: `references/kernel-building.md`, `references/kernel-tests.md`, `scripts/rounds.py`, `templates/KERNEL-BRIEF.md`; what paid in their serving engine: `references/engine-gains.md`. Ideas and cited figures in our own words; no text or code copied |
| MIT HAN Lab | The kernel contest of MLSys 2026 and its report (no licence file) | https://github.com/mit-han-lab/mlsys2026-flashinfer-contest | What teams of agents won with, and which tests they got past: ideas only |
| Authors of the papers | How agents write GPU kernels and where their tests fail: [2605.23215](https://arxiv.org/abs/2605.23215) (FastKernels), [2606.26453](https://arxiv.org/abs/2606.26453), [2608.12700](https://arxiv.org/abs/2608.12700), [2608.17071](https://arxiv.org/abs/2608.17071), [2610.38329](https://arxiv.org/abs/2610.38329) | arXiv | Figures, each cited where it stands, in `references/kernel-building.md` and `references/kernel-tests.md` |
| Zhe Jia and co-authors; Matt Martineau; Massimiliano Fasi and co-authors | Measurements of a V100: latencies and caches ([1804.06826](https://arxiv.org/abs/1804.06826)), reads from scattered places (thesis, Bristol 2019), how the tensor cores round ([2020](https://eprints.maths.manchester.ac.uk/2774/)) | in the first column's papers | Facts about the card in `references/volta-facts.md`, marked UPSTREAM |
| turboderp; Avifenesh; LibertAIDAI | exllamav3 (the EXL3 format); the EXL3 and NVFP4 packs of DeepSeek-V4.1-Flash-1214 | https://github.com/turboderp-org/exllamav3, https://huggingface.co/Avifenesh, https://huggingface.co/LibertAIDAI | Formats and weights of the December builds |
| Phil Tompkins (philbert440) | An earlier DeepSeek-V4.1 stack on V100s | https://github.com/philbert440/deepseek-v4.1-v100 | Upstream sweep list |
| 0rand, Elevatormusic and the TensorFold contributors | TensorFold and DGX Spark recipes | https://github.com/0rand, https://github.com/Elevatormusic/TensorFold | Ideas from other hardware |
| ggml-org | GGUF and its quantization formats | https://github.com/ggml-org/ggml | Formats |
| DeepSeek | DeepSeek-V4.1-Flash, DeepGEMM, FlashMLA | https://huggingface.co/deepseek-ai, https://github.com/deepseek-ai | The model the builds served; kernel ideas |
| NVIDIA | Volta architecture whitepaper, PTX ISA, CUDA documentation, the NVFP4 pack of DeepSeek-V4.1-Flash-1017 | https://docs.nvidia.com/cuda/ | Facts about the card; the expert weights of the NVFP4 builds |
| gilby | volta-nvfp4 | https://github.com/gilby/volta-nvfp4 | Upstream sweep list |
| 0xSero | `bench/hillclimb.py` of Inkling-Small-2-Sparks: the hill-climb driver design (step / measure / status, JSON state and JSONL history, one-setting candidate ladder with reasons, safety rails, revert on boot failure, quality as a hard gate, contended runs not comparable). Adapted (rewritten, generic, with our gates on top) in `skills/pli-volta-builder/scripts/hill_climb.py` under Apache-2.0 | https://github.com/0xSero/Inkling-Small-2-Sparks (Apache-2.0) | The automated loop of phase 6 (`references/phases/06-optimization-loop.md`) |
| 0xSero | Sweep outcome states (valid, rejected, unsupported, unrun, infrastructure-invalid) and frozen run manifests: the idea only, no code (the repository has no licence file) | https://github.com/0xSero/omarchy-local-intelligence | Recording losses and run identity |
| 0xSero | Median-of-repeats speed sweeps on public prompt text: the practice, no code copied | https://github.com/0xSero/inkling2-exl3 (MIT) | Testing method |
| Anthropic | The Agent Skills format and skill-creator guidance | https://github.com/anthropics/skills | The skill's structure |

PLI Labs' own: the campaign method (phases, gates, the amendment form, the pair rule, the lessons), the scripts in
`skills/pli-volta-builder/scripts/`, and the builds listed in the README.
