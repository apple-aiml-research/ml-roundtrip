#
# For licensing see accompanying LICENSE file.
# Copyright (C) 2026 Apple Inc. All Rights Reserved.
#

"""Complete round trip with a Hugging Face model, end to end, on a few formulas.

    uv run --with transformers --with torch --with sympy --with numpy python examples/hf_roundtrip.py \
        --model Qwen/Qwen3-1.7B --n 20

The model is both writer and reader (the diagonal cell of the communication matrix). To use
another stack (vLLM, an API, ...) replace generate() and nothing else. Scores from a tiny model
are not meaningful; the point is that the pipeline runs and counts correctly.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reference"))
import oracle   # noqa: E402
import prompts  # noqa: E402


def load_generate(model_name: str):
    """The ONLY model-specific code. Returns generate(prompt) -> str (greedy, no thinking)."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype="auto")
    model.eval()

    def generate(prompt: str, max_new_tokens: int = 200) -> str:
        text = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False,
                                       add_generation_prompt=True, enable_thinking=False)
        ids = tok(text, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=max_new_tokens, do_sample=False)
        return tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    return generate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-1.7B")
    ap.add_argument("--domain", default="arithmetic", choices=["arithmetic", "logic"])
    ap.add_argument("--n", type=int, default=20, help="formulas, spread evenly over the selected depths")
    ap.add_argument("--max-depth", type=int, default=3, help="easy formulas first; tiny models fail deep ones")
    ap.add_argument("--writer-shots", type=int, default=0)
    ap.add_argument("--reader-shots", type=int, default=3)
    ap.add_argument("--out", type=Path, default=Path("records.json"))
    a = ap.parse_args()

    suite = [e for e in json.load(open(ROOT / "data" / f"{a.domain}.json"))["expressions"]
             if e["depth"] <= a.max_depth]
    step = max(len(suite) // a.n, 1)
    formulas = suite[::step][: a.n]
    topics = prompts.sample_topics(a.domain, len(formulas))
    guard = oracle.arithmetic_guard if a.domain == "arithmetic" else oracle.logic_guard
    equiv = oracle.arithmetic_equivalent if a.domain == "arithmetic" else oracle.logic_equivalent

    generate = load_generate(a.model)
    records = []
    for e, topic in zip(formulas, topics):
        names = prompts.variables(a.domain, e["template"])
        problem = generate(prompts.build_writer_prompt(a.domain, e["template"], topic, a.writer_shots))
        ok, reason = guard(problem, names)
        raw, parsed, correct = "", "", False
        if ok:                                       # a guard failure is a miss, the reader never sees it
            raw = generate(prompts.build_reader_prompt(a.domain, problem, names, a.reader_shots), 100)
            parsed = oracle.parse_answer(raw, logic=a.domain == "logic")
            correct = equiv(parsed, e["template"])
        records.append(dict(writer=a.model, reader=a.model, template=e["template"], depth=e["depth"],
                            topic=topic, problem=problem, guard_ok=ok, guard_reason=reason,
                            raw_answer=raw, parsed=parsed, correct=correct))
        print(f"{'OK ' if correct else '-- '} {e['template']}  ->  {parsed or reason or '(empty)'}")

    a.out.write_text(json.dumps(records, indent=2))
    n = len(records)                                 # denominator = every formula, failures included
    print(f"\nself-communication: {sum(r['correct'] for r in records)}/{n}")
    print(f"guard failures: {Counter(r['guard_reason'] for r in records if not r['guard_ok'])}")
    print(f"empty problems: {sum(r['problem'] == '' for r in records)}, "
          f"empty answers: {sum(r['guard_ok'] and r['raw_answer'] == '' for r in records)}")
    print(f"records saved to {a.out}")


if __name__ == "__main__":
    main()
