# The Communication Bottleneck: A Round-Trip Study of Tree-Structured Expression Serialization in Language Models

Companion material for the NeurIPS 2026 paper [*The Communication Bottleneck: A Round-Trip Study of Tree-Structured Expression Serialization in Language Models*](https://arxiv.org/abs/2609.21509).

![The round-trip protocol: a generator turns an expression e into a word problem w, an extractor recovers an estimate of e from w alone, and SymPy checks whether the two are equivalent.](assets/fig1.png)

*Figure 1 of the paper. The word problem is the only thing that passes from writer to reader.*

**Not a framework, a kit.** Every lab serves models differently: local GPUs, hosted APIs, batch queues, custom decoding, so a benchmark harness that guesses your setup breaks on it. Instead we provide the parts that are hard to get right: the exact data, the exact prompts, a trusted oracle, and a specification. You bring your own models. If you just want to try it, the [Hugging Face example](examples/hf_roundtrip.py) runs a full round trip with a few lines to change. If you have access to a strong coding agent, point it at [`SPEC.md`](SPEC.md): it contains the full instructions to build a harness for your own inference stack.

**Why a round trip.** Benchmarks usually test whether a model can read or solve a task. Models also write for other models: prompts, tool calls, plans, data. Writing is hard to score directly, because there is no single right output. The round trip turns it into something checkable. A *writer* turns a formula into a word problem, a *reader* turns the problem back into a formula, and SymPy decides if the two formulas are equivalent. If the formula survives, the writer was clear and the reader was accurate; if not, information was lost on the way. Because the answer is verified by an oracle, with no judge model and no reference text, the test is cheap and objective.

**The matrix.** Run every model as writer and as reader against every other. Row and column averages of the resulting communication matrix separate reading skill from writing skill. One cell is one (reader, writer) pair.

## Quick start

The commands below use [uv](https://docs.astral.sh/uv/getting-started/installation/); install it first if you don't have it.

A complete round trip, runnable as-is with any Hugging Face model:

```bash
uv run --with transformers --with torch --with sympy --with numpy \
  python examples/hf_roundtrip.py --model Qwen/Qwen3-1.7B --n 20
```

[`examples/hf_roundtrip.py`](examples/hf_roundtrip.py) is the reference harness (about 90 lines): it writes a word problem, applies the guard, reads it back, checks equivalence with SymPy, and saves one record per formula with the self-communication score. **All model-specific code is the single function `load_generate()`**, so to run on vLLM, an API or your own stack, replace that function and keep the rest. Models under about 1B parameters mostly fail the guard, so the score is only meaningful for larger ones.

Check your environment with `uv run --with scipy --with scikit-learn reference/selftest.py`. The reference code needs `sympy`, `numpy`, `scipy` and `scikit-learn`; the example adds `transformers` and `torch`. Never print or `cat` the data files; load them in code.

## Files

| File | What it gives you |
|---|---|
| `examples/hf_roundtrip.py` | **Complete working round trip** with a Hugging Face model. Start here. |
| `SPEC.md` | Protocol, scoring, record schema, pitfalls. |
| `data/arithmetic.json`, `data/logic.json` | The paper's suites: 2,450 arithmetic formulas (depths 2–6) and 1,970 propositional-logic formulas (depths 2–5). |
| `data/README.md`, `data/GENERATION.md` | Data schema, and how the suites are generated. |
| `prompts/arithmetic.md`, `prompts/logic.md` | Exact writer and reader prompts, exemplars, topic lists. |
| `prompts/structured.md` | Lossless-channel baseline (JSON / S-expression), described without code. |
| `reference/prompts.py` | The prompts above as code, byte-identical. |
| `reference/oracle.py` | Answer parsing, SymPy equivalence, leakage guards. |
| `reference/generate.py` | Regenerates both data files exactly. |
| `reference/rasch.py` | Rasch fit: reading and writing skill, full, self-only and anchored. |
| `reference/selftest.py` | Runs all the reference checks in one command. |

## License

Code: Apple Sample Code License, see [`LICENSE`](LICENSE).

## Citation

```bibtex
@inproceedings{suau2026communication,
  title     = {The Communication Bottleneck: A Round-Trip Study of Tree-Structured Expression Serialization in Language Models},
  author    = {Suau, Xavier and Ferrando, Alex and Zappella, Luca and Bengio, Samy},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2026},
  eprint    = {2609.21509},
  archivePrefix = {arXiv},
  url       = {https://arxiv.org/abs/2609.21509}
}
```
