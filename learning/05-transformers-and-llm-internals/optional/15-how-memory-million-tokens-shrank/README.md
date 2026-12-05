<!-- ai-map:start -->
# How the memory for a million tokens shrank 150,000 times

**[Open the article](https://three.dev/blog/how-the-memory-for-a-million-tokens-shrank)**

- **By:** three.dev · Ximo Guanter
- **Stage:** Stage 5: Transformers and LLM internals
- **Role:** Optional depth
- **Time:** ~0.4 h · **Cost:** Free
- **Map id:** `K75`

## What it covers

Traces how the GPU memory for a million-token context fell from about 130 TB to under 1 GB, explaining FlashAttention, grouped-query attention, multi-head latent attention, KV-cache quantization, sparse attention, token merging and cross-layer cache sharing.

## Why it's on the map

A readable bridge from attention basics to why long context became affordable; read after the transformer internals material and before inference/serving topics (Nov 24, 2026).

_The part above is generated from the AI Map by `learning/sync_ai_map.py`. Everything after this block is yours and survives a re-run._
<!-- ai-map:end -->

## Status

- [ ] Started
- [ ] Finished

## Notes

