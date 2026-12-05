<!-- ai-map:start -->
# Karpathy: Intro to LLMs and Deep Dive into LLMs

**[Open the talks](https://www.youtube.com/@AndrejKarpathy/videos)**

- **By:** Andrej Karpathy
- **Stage:** Stage 0: Orientation
- **Role:** Core: do this
- **Time:** ~5 h · **Cost:** Free
- **Map id:** `E17`

## What it covers

Non-coding talks on how ChatGPT-style models are pretrained, fine-tuned and used. Start with the 1-hour 'Intro to Large Language Models', then the 3.5-hour 'Deep Dive into LLMs like ChatGPT' (2025).

## Why it's on the map

The same channel hosts Zero to Hero, which is in Stage 5.

_The part above is generated from the AI Map by `learning/sync_ai_map.py`. Everything after this block is yours and survives a re-run._
<!-- ai-map:end -->

## Status

- [x] Started
- [ ] Finished

## Notes

- llama-2-70b has 2 files - weights 140gb because each 
has 2 bytes and a run.c that is needed to run the model.
- To compile the weight for this model you need ~6000 GPUs, $2M, TBs of data processed for 12 days.
# Model inference
  - Pick a word and try to predict the next word.
  - The predicted word is converted into tokens, appended to the sentence and is fed again at the beginning tto try and predict the next word.

- **Attention architectures:**
  - Causal attention processes context from left to right.
  - Bidirectional attention considers context from both directions.
  - Most modern generative LLMs use causal attention and autoregressive generation.


![img.png](img.png)

In practice, models use a KV cache to avoid recomputing previously calculated attention keys and values at every generation step.

## **2. Left-to-right vs. bidirectional architectures**

This is not necessarily a distinction between old and new architectures.

**Autoregressive / causal attention (GPT)**

Each token can attend to preceding tokens, but not future tokens.

**Bidirectional attention (BERT)**

A token can attend to context on both its left and right.

| Architecture    | Attention                             | Examples      |
| --------------- | ------------------------------------- | ------------- |
| Decoder-only    | Causal, left-to-right                 | GPT, Llama    |
| Encoder-only    | Bidirectional                         | BERT, RoBERTa |
| Encoder-decoder | Bidirectional encoder, causal decoder | T5, BART      |

Modern GPT-style LLMs still generate tokens sequentially from left to right.

Bidirectional attention does **not** mean generating a sentence from both ends simultaneously.

# Dreaming
The term "dreaming" is a metaphor. The model is generating text based on learned patterns encoded in its weights, rather than necessarily retrieving existing documents from the internet.

# Training The Assistant
- Pretraining: acquires general knowledge and capabilities.
- Post-training: adapts capabilities and behaviour towards desired outcomes.
- Fine-tuning: updates pretrained model weights for specific tasks, domains or behaviours.

```mermaid
graph TD
    A[Pretraining] --> B[Base model]
    B --> C[Post-training]
    C --> D[Supervised fine-tuning]
    C --> E[Preference optimization]
    C --> F[Reinforcement learning]
    D --> G[Instruction-following model]
    E --> G
    F --> G
```

