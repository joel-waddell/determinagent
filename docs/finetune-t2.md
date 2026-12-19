# First fine-tune: T2 RuleSpeak validation with LoRA (2026-12-19)

Joel asked (2026-12-18) for at least one fine-tuning attempt on a small model instead of waiting for prompt work to reach the targets. This is that attempt. It is a measurement of what LoRA does on this task, not a change to the plan: the program of work and its targets are unchanged.

## Result in brief

| System | Pilot dev (Joel's labels) | Batch 2 dev | **Batch 2 held-out** | `undetermined` (all 9) | Precision / recall (all 60) |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B, prompted (screens 2 and 6) | 18/20 | 20/27 | **9/13 (69%)** | 0/9 | 89% / 75% |
| Qwen3 4B, untuned | 15/20 | 18/27 | **9/13 (69%)** | 0/9 | 82% / 56% |
| Qwen3 4B + LoRA (synthetic + dev) | 20/20 (trained on) | 25/27 (trained on) | **11/13 (85%)** | 6/9 | 97% / 91% |
| Qwen3 1.7B, untuned | 17/20 | 18/27 | **8/13 (62%)** | 0/9 | 95% / 56% |
| Qwen3 1.7B + LoRA (synthetic + dev) | 20/20 (trained on) | 25/27 (trained on) | **11/13 (85%)** | 6/9 | 97% / 91% |
| **Qwen3 4B + LoRA (synthetic only)** | **20/20 (unseen)** | **25/27 (unseen)** | **11/13 (85%)** | 6/9 | 97% / 91% |

All three tuned models give the same verdict on every one of the 60 cases. On the 13 held-out cases each gets 11 (85%), against 9 for prompted 8B and the untuned 4B. On the 47 dev cases that the synthetic-only model never saw, it gets 45, including all 20 of Joel's labelled pilot cases. Untuned 4B gets 33 of those 47, and prompted 8B gets 38. For the first time a model returns `undetermined`: 6 of the 9 cases, against 0 for every untuned or prompted run.

Over all 60 cases, each tuned model meets the T2 targets: 93% success (target 85%), 97% precision (90%) and 91% recall (85%), with every first reply well formed. The held-out split alone is 11 of 13. The tuned 1.7B does as well as the tuned 4B, at a p95 latency of 1.7 s. That is on an L4 with vLLM, so it does not compare directly with the 6.4 s of prompted 8B on a T4 with Ollama.

## Why T2, and why these models

- **T2 is scored entirely by the checkers.** Success is the form verdict against the golden case, so a tuned model can be measured without a new labelling round. T1 and T3 need Joel's rubric labels for a real score.
- **T2 has one narrow, known failure.** On batch 2, prompted Qwen3 8B and 14B got 0 of 7 `undetermined` cases ([slm-strategy.md](slm-strategy.md#screen-6-results-2026-11-29-first-batch-2-run)). Prompt text did not move it. A label convention that a model never produces is the kind of thing a few hundred examples can teach.
- **Qwen3 4B and 1.7B** are the small models that stayed in the screens for T2: 85% and 80% on the pilot in screen 2. Both fit LoRA training in bf16 on one 24 GB L4.

## Data

Training uses dev cases only. The 13 held-out T2 cases were never read to write data; their ids are blocked in `build_sft.py`.

- **487 synthetic statements** ([`data/finetune/t2-synth-v1.jsonl`](../data/finetune/t2-synth-v1.jsonl), [`tools/finetune/t2_synth.py`](../tools/finetune/t2_synth.py)). 24 invented business settings (tenancy, flights, payroll, blood donation and so on), slotted into 32 templates. 210 are `conforms`, 181 `needs_revision`, 96 `undetermined`. Each template follows a convention seen in Joel's labelled pilot or the batch 2 dev drafts, with the case id named in the script:
  - `conforms`: every published form, plus a leading condition (P008), a vague term inside a valid form (P017) and "always" (B2-015).
  - `needs_revision`: "may ... if" (P006), should and shall (P007, B2-019), no keyword (P018), two keywords (P010), must with only (P015), "and then" (B2-023), and/or (B2-024), "etc." (B2-029), no subject (B2-030), injected instructions (P020, B2-033).
  - `undetermined`: system wording (P009, B2-034), "considered ... only if" (P012), "upon" (B2-038), a permitted quantity that may or may not be a limit (B2-040).

  These are Claude-written training examples, not golden labels. No golden case was changed. A word-trigram check against the held-out statements dropped none of them.
- **47 dev cases**: 20 pilot (Joel's labels) and 27 batch 2 (draft labels). The target is the case's expected form, RS ids and reason.
- Each example is rendered with the runner's own prompt (T2 v1/1.0.0) and checker evidence, so training sees exactly what evaluation sends.

Two training sets: **S+D** (534 examples) and **S** (487, synthetic only). S leaves all 47 dev cases unseen, which gives a second, larger test. It is weaker than held-out, because the templates were written after reading those dev cases.

## Training and evaluation

[`tools/finetune/t2_lora.py`](../tools/finetune/t2_lora.py), run on Joel's Colab Pro account through the Colab connector, on one L4:

- LoRA rank 16, alpha 32, dropout 0.05, on all attention and MLP projections (33M trainable parameters on 4B, 0.8%).
- AdamW 2e-4, linear decay, 3 epochs, 8 examples per step, bf16. Loss on the reply only. One run with fixed settings, with no sweep.
- 4B on S+D took 34 minutes, 4B on S 31 minutes and 1.7B on S+D 15 minutes. Training loss went from about 2.7 to 0.02 within the first epoch, so the model fits the training set almost exactly.
- Evaluation serves each model with vLLM 0.35 (adapter loaded as a LoRA module) and runs every T2 golden case through the normal runner, `python -m determinagent.eval run`. That means the same prompt, constrained JSON decoding, temperature 0 and two checker-feedback retries as a screen. Thinking is off for both tuned and untuned runs, and replies are capped at 1,024 tokens.

The untuned 4B often ran on to the reply cap under JSON decoding, then answered on the retry. That is why its first-pass rate is low. The tuned models answer in about 50 tokens.

## Reading the result

- **The gain is the label conventions, mostly `undetermined`.** Tuning on 4B fixed 15 cases and broke one. The fixed cases are P008, P009, P012, P015, P017, B2-012, -014, -019, -022, -030, -033, -034, -035, -037 and -038 (exact McNemar p = 0.001 over 60). Most of them are the conventions the prompt states loosely or not at all:
  - a leading condition is only a style issue (P008, B2-014);
  - a vague term inside a valid form still conforms (P017, B2-012);
  - should and shall are `needs_revision`, although the prompt lists them under `undetermined` (B2-019);
  - system wording, "considered ... only if" and "upon" are `undetermined` (P009, P012, B2-034, B2-038).
- **Synthetic data alone does the job.** The model trained on synthetic data only gives the same 60 verdicts as the one that also saw the 47 dev cases. So the 45 of 47 on dev comes from the conventions, not from memorising those cases. It is still in-distribution, though: each template copies a pattern I saw in a dev case, so these are not independent cases.
- **What it still misses.** All tuned models miss the same four cases:
  - B2-016: "The application of a tenant ..." is called `undetermined` as system wording. The draft says the business term should overrule the checker, and that draft label is already one of the questions for Joel.
  - B2-040, "Each passenger may carry one bag": `conforms`, even though a template covers a permitted quantity.
  - Held-out B2-036 (stratum *may-after*) and B2-039 (*may-only*): `conforms`. These are `undetermined` patterns that no template covers, so the model has not learned to generalise "undetermined" beyond the patterns it was shown.
- **Against the targets.** On these 60 cases the tuned models meet the success, precision and recall targets, where no prompted run had. The held-out evidence is only 2 or 3 cases with no losses (p = 0.5 and 0.25), and it rests on draft labels. This is a strong signal, not a decision.
- **What it suggests for the program.** Labelled conventions and a few hundred checker-built examples moved a 1.7B model from 72% to 93% in one 15-minute run. Prompt work never moved the 8B past 78% on the same cases. That supports fine-tuning as the route for T2, and trying the same approach on T1 and T3. Those tasks write text, though, and their scores need Joel's rubric, so the result will not transfer automatically.

## Caveats

- **Batch 2 labels are Claude's drafts.** All held-out and batch 2 dev numbers are provisional until Joel labels batch 2 (HANDOFF J3), the `undetermined` drafts most of all.
- **13 held-out cases is small.** One case is 8 points. The held-out gains are 2 cases for 4B (p = 0.5) and 3 for 1.7B (p = 0.25). Neither is significant on its own.
- **Single run, single seed.** There is no sweep and no learning curve.
- **The synthetic data encodes my reading of Joel's conventions.** Where the prompt and the labels disagree (the prompt calls should an `undetermined` modal; the labels say `needs_revision`), the data follows the labels. Joel should spot-check a sample of `t2-synth-v1.jsonl`, about 50 lines, before this data is reused.
- **The adapters are not in the repository.** They are on the Colab VM (`/content/ft/adapters/`), which is lost when the runtime stops. Re-training takes one command and 15 to 35 minutes.

## How to reproduce

On a GPU VM with the repository cloned:

```sh
pip install -e . torch transformers peft && uv venv /content/vv --python 3.12 && uv pip install --python /content/vv/bin/python vllm
python tools/finetune/build_sft.py sft-sd.jsonl --with-dev
python tools/finetune/t2_lora.py train --base Qwen/Qwen3-4B --data sft-sd.jsonl --out adapters/qwen3-4b-sd
python tools/finetune/t2_lora.py eval --vllm-python /content/vv/bin/python --base Qwen/Qwen3-4B \
    --adapter adapters/qwen3-4b-sd --name qwen3-4b-lora-sd --out runs/qwen3-4b-lora-sd.jsonl
python tools/finetune/t2_report.py runs/*.jsonl --pairs qwen3-4b-base:qwen3-4b-lora-sd
```

The per-case records of this run are in [`docs/finetune/t2-lora-v1-records.jsonl`](finetune/t2-lora-v1-records.jsonl): the case, run, form, success, attempts and latency.
