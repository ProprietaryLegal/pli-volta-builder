---
license: <mit | apache-2.0 | other: as the original's licence says>
base_model: <maker/model>
base_model_relation: quantized
pipeline_tag: text-generation
tags:
  - <format, e.g. exl3>
  - moe
  - v100
---

# <Name of the weights>

**<Model> with every <routed expert> at <2.8> bits, made to run on <eight 32 GB cards>.** Engine, kernels and start scripts:
**[<build name>](<URL of the code>)**. These weights do nothing without an engine that knows the format.

On <8 x Tesla V100-SXM2-32GB, 200 W a card> that build reads a cold text of 128,000 tokens at **{{read_128000_read_per_s:,.0f}} tokens a second** and
writes **{{write_prose_1000_0_write_per_s:,.0f}} tokens a second** in one chat (measured {{bench_date}}, commit `{{commit}}`; conditions and all other figures on the build's page).

## Run it

```bash
git clone <URL of the code> && cd <folder>
<command that downloads these weights to where the build looks, with the revision pinned>
<command that starts it>
<one request, and what comes back>
```

Needs: <cards and memory each, main memory, disk, driver and CUDA version>. Other cards: <what is known, or "not tried">.

## What was done to the original

| Part | Original | Here | Bytes |
|---|---|---|---|
| <routed experts> | <FP8> | <EXL3 2.8 bits a weight> | {{experts_gib:.0f}} GiB |
| <everything else> | <FP8> | <unchanged> | {{rest_gib:.0f}} GiB |

Made from `<maker/model>` at revision `<...>` with <tool, version>, <calibration text: public, what, how much>. Every file with its sha256: `<SHA256SUMS>`.
How it was chosen: <the candidates, how they were scored, why this one>.

## Is it as good as the original?

| Public question set | Questions | Original | These weights | Two runs of one model differ by |
|---|---|---|---|---|
| <name> | <n> | {{score_a_original:.1f}} | {{score_a_here:.1f}} | {{score_a_spread:.1f}} |

Same prompts, same settings (<temperature, longest answer, thinking on or off>), original served by <whom>, on {{date}}. What these sets do not show: <long texts, other
languages, tool calls ...>.

## Limits
<Longest context tried; what fails; what was never tested; when to take another version instead.>

## Licence and thanks
<The original's licence, kept in this repository as LICENSE; format by <handle, link>; packs or tools by <handle, link>. The full list: CREDITS in the code's repository.>
