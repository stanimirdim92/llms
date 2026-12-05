<!-- ai-map:start -->
# Cross-request KV cache exposure in the GLM-5.3 Workers AI model, and our remediation with SGLang

**[Open the article](https://blog.cloudflare.com/kv-cache-exposure-remediation/)**

- **By:** Cloudflare · Michelle Chen
- **Stage:** Stage 9: Production: MLOps and LLMOps
- **Role:** Optional depth
- **Time:** ~0.5 h · **Cost:** Free
- **Map id:** `K78`

## What it covers

Postmortem of an inference-serving bug where an undersized paged KV pool plus a rejected-request path in SGLang's disaggregated prefill/decode mode let 155 responses attend over stale KV pages from other customers' requests, with timeline, root cause, upstream fixes and hardening steps.

## Why it's on the map

Published Oct 26, 2026. A rare, detailed look at how LLM serving internals (paged KV cache, prefill/decode disaggregation) can turn into a cross-tenant data leak; useful when you move from calling APIs to self-hosting models with vLLM or SGLang.

_The part above is generated from the AI Map by `learning/sync_ai_map.py`. Everything after this block is yours and survives a re-run._
<!-- ai-map:end -->

## Status

- [ ] Started
- [ ] Finished

## Notes

