# MODELS.md

## Model
Qwen3 1.7B, Q4_K_M (4-bit GGUF), via Ollama tag `qwen3:1.7b`.

## Licence
Apache License 2.0 — https://www.apache.org/licenses/LICENSE-2.0
Date I read it: 2026-12-05

## The five questions
1. **Use** — Apache 2.0 lets me use, modify, and distribute the model, including commercially, with almost no restrictions.
2. **Caps or bans** — No caps on users or outputs in the licence itself. (Ollama's hosting is separate.)
3. **Rules for new models** — If I redistribute or fine-tune, I must keep the licence and NOTICE file, and state changes. No copyleft on my own code.
4. **Credit** — I must keep the copyright and licence notice, but I don't have to credit Qwen in my UI.
5. **Does it fit** — Yes. Private personal assistant use is fully allowed.

## Memory maths (Codespace 2-core, CPU)
- Weights: 2.0B params × 4 bits ÷ 8 ≈ 1.0 GB (Q4_K_M file ~1.4 GB on disk)
- KV cache + runner overhead + margin: ~1.5–2 GB
- Total RAM at run time: ~3 GB — fits a 2-core Codespace or a modest laptop.
