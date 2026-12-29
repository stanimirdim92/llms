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
- To train the weights for this model you need ~6000 GPUs, $2M, TBs of data processed for 12 days.
# Model inference
  - Pick a word and try to predict the next word.
  - The predicted token is converted into a word, appended to the sentence and is fed again at the beginning tto try and predict the next word.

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
- The term "dreaming" is a metaphor. The model is generating text based on learned patterns encoded in its weights, rather than necessarily retrieving existing documents from the internet.
- Hallucination is part of dreaming.
Dreaming describes what and how the model can generate, while hallucination provides realistic-looking false information based on the training patterns.

### Example
Dreaming: The model generates a fictional Amazon product listing for a book that doesn't exist. This is fine if we requested fictional content.

Hallucination: We ask the model for the ISBN of an existing book, and it invents one instead of acknowledging that it doesn't know.

# Training The Assistant
### Stage 1 Pretraining:  
- Models learn broad patterns from huge text corpora by predicting missing or next tokens. - this is where the model is created llama-2-70b

### Stage 2 Post-training: adapts capabilities and behaviour towards desired outcomes.
- Fine-tuning into an assistant: 
- Raw pretrained models are document completers, not chat assistants; instruction tuning and RLHF shape them to answer questions helpfully and follow directions.

### Reinforcement Learning from Human Feedback (RLHF)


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
    
    style A fill:#ff6b6b
    style B fill:#4ecdc4
    style C fill:#45b7d1
    style D fill:#96ceb4
    style E fill:#feca57
    style F fill:#ff9ff3
    style G fill:#54a0ff
```

ME: so we have lllama-2-70b. this is pre training. the model first train on 10TB of data for example.

Post  traininbg is part two after we have the weight. and the first part is to give me a dataset with input -> output(correct answer written from a human)

After that we have an assistant, a better model trained usually on one specific topic

After that we apply DPO RLHF etc?

AI: Yes, you have the general idea. There is one important correction: **post-training does not necessarily specialize a model in one specific topic.** It can produce a general-purpose assistant.

Let's use Llama 2 70B as an example.

## **1. Pretraining**

- Collect a massive dataset (e.g. 10 TB of text and code).
- Tokenize the dataset.
- Train the neural network through next-token prediction.
- Update the model weights through backpropagation.
- Produce a pretrained base model with 70 billion parameters.

**Result:** Llama 2 70B Base.

It can generate text, but it is not explicitly trained to behave as an assistant.

## **2. Post-training — Supervised Fine-Tuning (SFT)**

Take the pretrained weights and train the model further using a dataset of desired input-output pairs.

```
{
  "input": "What is Redis?",
  "output": "Redis is an in-memory data store commonly used for caching, messaging and queues."
}
```

These answers can be written by humans, generated by stronger models, or produced using a combination of both.

The model learns:

- Instruction following.
- Question answering.
- Desired response formats.
- Conversational behaviour.
- Domain-specific capabilities, if specialization is intended.

**Result:** An instruction-following model.

## **3. Post-training — Preference optimization**

Now we can improve the quality of its responses.

For example, a preference dataset might contain:

```
{
  "input": "What is Redis?",
  "chosen": "Redis is an in-memory data store supporting multiple data structures.",
  "rejected": "Redis is a relational database similar to MySQL."
}
```

Different techniques can use this feedback:

| Technique | How it works                                                             |
| --------- | ------------------------------------------------------------------------ |
| SFT       | Learn from desired answers.                                              |
| DPO       | Directly optimize the model to prefer chosen over rejected answers.      |
| RLHF      | Optimize the model using a reward signal derived from human preferences. |
| RLVR      | Optimize the model using verifiable outcomes, such as passing tests.     |

**DPO and RLHF are not necessarily consecutive steps.** They can be alternative approaches, and the exact training pipeline varies between models.

Generate responses without updating model weights.

The key thing to remember is that **both pretraining and post-training modify model parameters.** Inference does not.

- Pretraining builds the foundation. 
- SFT teaches desired behavior through demonstrations. 
- Preference optimization and reinforcement learning further refine that behavior.

![img_1.png](img_1.png)

https://www.youtube.com/watch?v=7xTGNNLPyMI&t=83s

# PRETRAINING:
#### STEP 1
We want a large diversity with high quality documents and many of them.
![img_2.png](img_2.png)

https://huggingface.co/spaces/HuggingFaceFW/blogpost-fineweb-v1