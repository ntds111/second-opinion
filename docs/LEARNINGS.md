# Learnings: the method behind tofu-redact's model

> For Nurgul and Shashwat: data and platform engineers, new to training language models. What we did,
> what it is called, where it sits in maths, statistics and IT, and who built the pieces. Every paper
> below was checked against arXiv on Sun 29 Nov 2026.

## What we did, in one paragraph

We used **knowledge distillation**. A big model, the *teacher* (GLM 5.3, in the cloud), writes example
inputs (chunks of state files, plans, CI logs) and the right answers for our one narrow task: list the
secrets, internal hosts, names and prompt injections. A small model, the *student* (Qwen3.5 2B or 4B),
is fine-tuned on those examples until it gives the teacher's answers itself. Then we **quantize** it
(store each weight in about 4 bits instead of 16) so it runs offline on a laptop. Finally we **measure**
it on test rows it never saw, against simple baselines, to show the small model is worth having.

The idea in one sentence: *a big general model teaches a small specialist model one job, so the job
can run cheaply, privately and offline.*

## Start here: three papers

1. **Hinton, Vinyals and Dean (2015), [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531).**
   The paper that gave the method its name. Short and readable: a small model learns from a big
   model's answers instead of only from the original labels.
2. **Kim and Rush (2016), [Sequence-Level Knowledge Distillation](https://arxiv.org/abs/1606.07947).**
   The variant we actually use. For text, the student is trained on the *text the teacher generates*,
   not on the teacher's internal probabilities. We only reach GLM 5.3 through an API, so this is the
   only kind we can do.
3. **Hsieh et al. (2023), [Distilling Step-by-Step!](https://arxiv.org/abs/2305.02301).** Shows that
   small distilled models can beat much larger ones on a narrow task, with less data. That is our pitch.

For the whole field in one place: Xu et al. (2024), [A Survey on Knowledge Distillation of Large
Language Models](https://arxiv.org/abs/2402.13116). Read the introduction and the overview figures.

## The scientific method we used, and why

Training a model is an experiment. Each step below is a classic rule of experimental science, applied
to machine learning.

| What we did | The scientific rule | Why it matters |
|---|---|---|
| Agreed the labels and froze the test set **before** training | Define the measurement before the experiment | Nobody can move the goalposts after seeing the results |
| Test rows never go into training (hard rule 4) | Held-out data: train/test split, cross-validation (Stone 1974) | Otherwise we measure memory, not skill |
| Regex-only, Betterleaks-only and the untrained base model as rows in the results | A control group | "Lift" is the effect size compared with the control |
| Two teacher evaluations on the same set | Repeat the measurement to know its noise | A difference smaller than the noise (about ±0.016 here) is not real |
| One change per iteration | Change one variable at a time | Otherwise we can't tell which change helped |
| Reading the teacher's wrong answers, not just the score | Error analysis | The score says *how much* is wrong; the errors say *why* |
| A person reviews 15–20 test rows | Check the instrument's validity | Generated labels can be wrong; this catches it before every score depends on them |
| Cross-testing both students on both test sets (Pick 2) | Test on independent data | Each person's model has a "home advantage" on their own rows |
| Leak rate, precision, recall, F1 | Standard information-retrieval metrics (van Rijsbergen 1979) | Misses (leaks) and false alarms are different mistakes with different costs |
| An LLM judge scores the answers | Automated grading (Zheng et al. 2023) | Fast and consistent, with known biases, so we keep the same judge for every run |

## Where this sits

```
Mathematics
└─ Probability and statistics            how to learn from data, and how sure we can be
   └─ Machine learning                   models whose parameters are fitted to examples
      └─ Deep learning                   neural networks with many layers, fitted by gradient descent
         └─ Natural language processing  models that read and write text
            └─ Large language models     Transformers pre-trained on huge amounts of text
               └─ Model compression      making them small:
                  ├─ knowledge distillation   (what the student learns)
                  ├─ fine-tuning with LoRA    (how it is trained cheaply)
                  └─ quantization             (how it fits on a laptop)
```

The maths underneath, all of it used somewhere in our pipeline:

- **Linear algebra:** a model is mostly large matrices. LoRA learns small *low-rank* updates to them.
- **Calculus and optimization:** training follows the gradient of the error downhill (stochastic
  gradient descent and its successors).
- **Probability and information theory:** a model outputs a probability for each next word. Training
  minimises *cross-entropy*; classic distillation compares teacher and student with *KL divergence*.
- **Numerical analysis:** quantization represents each number with fewer bits and accepts a small,
  measured loss of accuracy. That's why we score the quantized model separately.

On the IT side, this is **MLOps** (data pipelines, evaluation, versioned datasets, deployment) and
**edge or on-device inference** (llama.cpp, GGUF files, a local server on `127.0.0.1`).

## The building blocks, step by step

| Year | Who | What | What it gave us |
|---|---|---|---|
| 1943 | McCulloch and Pitts | A mathematical model of a neuron | The basic unit of a neural network |
| 1948 | Shannon | Information theory | Entropy, and later the cross-entropy loss every language model is trained with |
| 1951 | Kullback and Leibler | KL divergence | A way to measure how far one probability distribution is from another, as in distillation |
| 1951 | Robbins and Monro | Stochastic approximation | The ancestor of stochastic gradient descent |
| 1958 | Rosenblatt | The perceptron | A machine that learns its weights from examples |
| 1986 | Rumelhart, Hinton and Williams | Backpropagation | An efficient way to compute gradients in multi-layer networks |
| 2006 | Buciluă, Caruana and Niculescu-Mizil | "Model Compression" (KDD 2006) | **The core of what we did:** label lots of synthetic data with a big model, then train a small model on it |
| 2013 | Ba and Caruana | [Do Deep Nets Really Need to be Deep?](https://arxiv.org/abs/1312.6184) | Small networks can mimic big ones |
| 2015 | Hinton, Vinyals and Dean | [Knowledge distillation](https://arxiv.org/abs/1503.02531) | The name, and the teacher/student framing |
| 2016 | Kim and Rush | [Sequence-level distillation](https://arxiv.org/abs/1606.07947) | Train the student on the teacher's generated text: our setup |
| 2017 | Vaswani et al. | [The Transformer](https://arxiv.org/abs/1706.03762) | The architecture of every model we used: GLM 5.3, Qwen3.5, Gemini |
| 2019 | Sanh et al. | [DistilBERT](https://arxiv.org/abs/1910.01108) | A distilled language model, 40% smaller, that kept most of the quality |
| 2020 | Gou et al. | [Knowledge Distillation: A Survey](https://arxiv.org/abs/2006.05525) | An overview of the pre-LLM methods |
| 2021 | Hu et al. | [LoRA](https://arxiv.org/abs/2106.09685) | Fine-tune by training small add-on matrices instead of the whole model. The distil labs config has `lora_r: 64` |
| 2022 | Wang et al. | [Self-Instruct](https://arxiv.org/abs/2212.10560) | An LLM writes its own training examples: our synthetic data generation |
| 2022 | Frantar et al. | [GPTQ](https://arxiv.org/abs/2210.17323) | 4-bit quantization of large models with little loss |
| 2023 | Gerganov and contributors | [llama.cpp](https://github.com/ggml-org/llama.cpp) and GGUF | Running quantized models on ordinary laptops: our `Q4_K_M` file and `llama-server` |
| 2023 | Dettmers et al. | [QLoRA](https://arxiv.org/abs/2305.14314) | Fine-tuning on top of a quantized model, on one GPU |
| 2023 | Zheng et al. | [LLM-as-a-Judge](https://arxiv.org/abs/2306.05685) | A strong model grades answers: how the platform scores base, student and teacher |
| 2023 | Hsieh et al. | [Distilling Step-by-Step!](https://arxiv.org/abs/2305.02301) | Small specialists beating large generalists on narrow tasks |
| 2024 | Xu et al. | [Survey: distillation of LLMs](https://arxiv.org/abs/2402.13116) | The map of today's methods |

## Our pipeline, step by step, with the idea behind each

| Our step | The idea | Paper |
|---|---|---|
| Teacher writes 150 test rows and 1,500 training rows | Synthetic data from an LLM | Self-Instruct (2022), Model Compression (2006) |
| Mutators (category, source) set the mix of rows | Stratified sampling: cover every case in known shares | Classic statistics |
| The validator rejects bad generated rows | Filter synthetic data before training | Self-Instruct (2022) |
| The student is fine-tuned on the teacher's answers | Sequence-level knowledge distillation, trained with LoRA | Kim and Rush (2016), LoRA (2021) |
| The judge scores base, student and teacher | LLM-as-a-judge, entity F1 rubric | Zheng et al. (2023) |
| Merge, convert to GGUF, quantize to `Q4_K_M` | Post-training quantization | GPTQ (2022), llama.cpp (2023) |
| Regex plus model in the product | Rules for fixed shapes, a learned model for meaning | (engineering, not one paper) |

## A caveat worth knowing

Classic distillation (Hinton 2015) trains the student on the teacher's full probability distribution
("soft targets"). We only get the teacher's final text, because GLM 5.3 runs behind an API, so ours is
the sequence-level, "black-box" kind. That's normal for LLMs today, and it's why the quality of the
generated rows (the validator, the review, the mix) matters so much: the student can only be as good as
the examples it sees.

## References without a link

- W. McCulloch and W. Pitts, "A logical calculus of the ideas immanent in nervous activity", 1943.
- C. E. Shannon, "A Mathematical Theory of Communication", 1948.
- S. Kullback and R. A. Leibler, "On Information and Sufficiency", 1951.
- H. Robbins and S. Monro, "A Stochastic Approximation Method", 1951.
- F. Rosenblatt, "The perceptron", 1958.
- M. Stone, "Cross-validatory choice and assessment of statistical predictions", 1974.
- C. J. van Rijsbergen, *Information Retrieval*, 1979.
- D. Rumelhart, G. Hinton and R. Williams, "Learning representations by back-propagating errors", *Nature*, 1986.
- C. Buciluă, R. Caruana and A. Niculescu-Mizil, "Model Compression", KDD 2006.
