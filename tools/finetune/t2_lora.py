"""LoRA fine-tune for T2 (RuleSpeak validation) and its evaluation against the untuned base.

Runs on a GPU VM (Colab or Kaggle) from a clone of the repository, after
``pip install -e . vllm peft``:

    python tools/finetune/t2_lora.py train --base Qwen/Qwen3-4B --data sft.jsonl --out adapters/4b-sd
    python tools/finetune/t2_lora.py eval --base Qwen/Qwen3-4B [--adapter adapters/4b-sd] --out runs/4b-sd.jsonl

``train`` is a plain PEFT loop with fixed settings (LoRA rank 16, alpha 32, dropout 0.05, on every
attention and MLP projection; AdamW at 2e-4 with a linear decay, 3 epochs, 8 examples per step).
The loss covers the assistant reply only. The prompt is the chat template with thinking off,
exactly what vLLM sends at evaluation time.

``eval`` starts a vLLM OpenAI-compatible server for the base model (with the adapter loaded as a
LoRA module when given), then runs every T2 golden case through the normal runner,
``python -m determinagent.eval run``, with constrained JSON decoding, temperature 0, thinking off,
a 1,024-token reply cap and two checker-feedback retries, as in a screen. The run file scores with
``python -m determinagent.eval score`` like any other.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

GOLDEN = ["golden/v1/pilot.yaml", "golden/v1/batch2.yaml"]


def train(a: argparse.Namespace) -> int:
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

    torch.manual_seed(a.seed)
    random.seed(a.seed)
    tok = AutoTokenizer.from_pretrained(a.base)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    model = AutoModelForCausalLM.from_pretrained(a.base, torch_dtype=dtype, device_map={"": 0})
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    cfg = LoraConfig(
        r=a.rank,
        lora_alpha=a.rank * 2,
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, cfg)
    model.print_trainable_parameters()

    rows = [json.loads(line) for line in Path(a.data).read_text(encoding="utf-8").splitlines()]
    data = []
    for r in rows:
        prompt = tok.apply_chat_template(
            r["messages"][:2], tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
        t_ids = tok(r["messages"][2]["content"] + "<|im_end|>\n", add_special_tokens=False)["input_ids"]
        data.append((p_ids + t_ids, [-100] * len(p_ids) + t_ids))
    print(f"{len(data)} examples, longest {max(len(x) for x, _ in data)} tokens", flush=True)

    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.0)
    steps = math.ceil(len(data) / a.accum) * a.epochs
    sched = get_linear_schedule_with_warmup(opt, int(0.05 * steps), steps)
    model.train()
    step, t0 = 0, time.time()
    for epoch in range(a.epochs):
        order = list(range(len(data)))
        random.shuffle(order)
        total, n = 0.0, 0
        for i, idx in enumerate(order):
            ids, labels = data[idx]
            out = model(input_ids=torch.tensor([ids], device=0), labels=torch.tensor([labels], device=0))
            (out.loss / a.accum).backward()
            total, n = total + out.loss.item(), n + 1
            if (i + 1) % a.accum == 0 or i + 1 == len(order):
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                sched.step()
                opt.zero_grad()
                step += 1
                if step % 10 == 0:
                    print(
                        f"epoch {epoch + 1} step {step}/{steps} loss {total / n:.4f} {time.time() - t0:.0f}s",
                        flush=True,
                    )
                    total, n = 0.0, 0
    model.save_pretrained(a.out)
    tok.save_pretrained(a.out)
    meta = {k: v for k, v in vars(a).items() if k != "func"} | {"steps": steps, "seconds": round(time.time() - t0)}
    Path(a.out, "training.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"adapter saved to {a.out} after {time.time() - t0:.0f}s", flush=True)
    return 0


def _wait(url: str, proc: subprocess.Popen, timeout: float = 900) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            raise RuntimeError(f"vLLM exited with {proc.returncode}")
        try:
            urllib.request.urlopen(url + "/models", timeout=5)
            return
        except OSError:
            time.sleep(5)
    raise TimeoutError("vLLM did not start")


def evaluate(a: argparse.Namespace) -> int:
    port = 8000
    served = "t2-lora" if a.adapter else "base"
    cmd = [
        a.vllm_python,
        "-m",
        "vllm.entrypoints.openai.api_server",
        "--model",
        a.base,
        "--served-model-name",
        "base",
        "--port",
        str(port),
        "--max-model-len",
        "8192",
        "--gpu-memory-utilization",
        "0.85",
        "--seed",
        "0",
    ]
    if a.adapter:
        cmd += ["--enable-lora", "--max-lora-rank", "64", "--lora-modules", f"t2-lora={a.adapter}"]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    log = open(Path(a.out).with_suffix(".vllm.log"), "w")
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    url = f"http://localhost:{port}/v1"
    try:
        _wait(url, proc)
        env = os.environ | {
            "DETERMINAGENT_EXTRA_BODY": json.dumps(
                {"chat_template_kwargs": {"enable_thinking": False}, "max_tokens": a.max_tokens}
            ),
            "DETERMINAGENT_TIMEOUT_S": "300",
        }
        parts = []
        for g in GOLDEN:
            part = Path(a.out).with_suffix(f".{Path(g).stem}.part")
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "determinagent.eval",
                    "run",
                    g,
                    "--task",
                    "rulespeak_validation",
                    "--model",
                    f"openai-compat:{served}@{url}",
                    "--out",
                    str(part),
                ],
                check=True,
                env=env,
            )
            parts.append(part)
        recs = []
        for p in parts:
            for line in p.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                r["system"] = a.name or (f"{a.base}+{Path(a.adapter).name}" if a.adapter else a.base)
                recs.append(r)
            p.unlink()
        Path(a.out).write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
        print(f"{len(recs)} records written to {a.out}", flush=True)
    finally:
        # vLLM runs its engine in a child process; stop the whole group so the GPU is freed.
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(60)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(required=True)
    t = sub.add_parser("train")
    t.add_argument("--base", required=True)
    t.add_argument("--data", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--epochs", type=int, default=3)
    t.add_argument("--lr", type=float, default=2e-4)
    t.add_argument("--rank", type=int, default=16)
    t.add_argument("--accum", type=int, default=8)
    t.add_argument("--seed", type=int, default=0)
    t.set_defaults(func=train)
    e = sub.add_parser("eval")
    e.add_argument("--base", required=True)
    e.add_argument("--adapter")
    e.add_argument("--out", required=True)
    e.add_argument("--name", help="the run's system name in the records")
    e.add_argument(
        "--max-tokens", type=int, default=1024, help="reply cap; a T2 reply is under 300 tokens, a runaway is not"
    )
    e.add_argument(
        "--vllm-python", default=sys.executable, help="the Python that has vLLM, when it lives in its own venv"
    )
    e.set_defaults(func=evaluate)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
