# Report · Sections 1–2: Introduction, Background and Related Work

Owner: @cerenyuksels · Issue #27

> This file is the source of Sections 1 and 2 of the report; `scripts/rapor_birlestir.py` places it into the Word template.
> Reference numbers ([1], [2] …) follow the order of first citation in these two sections and are already in the report-wide order.
> Table 1 is also the first table of the report.

---

## 1. Introduction

### 1.1 Problem statement and motivation

Large language models (LLMs) are models that can perform many tasks in natural language, such as answering questions, summarising text and writing code [1], [2]. Today the most common way to access these models is through cloud-based services: the user sends a question to the provider's server through an application programming interface (API), and the answer is returned over the internet. Although this approach makes the models easy to use, it raises three important problems:

- **Privacy:** Every text that is sent, for example personal notes, student documents or internal guidelines, is transmitted to a third-party server. In Türkiye, transferring personal data to a server abroad is subject to the Personal Data Protection Law No. 6698 [3]. For this reason, many institutions cannot send sensitive documents to cloud services.
- **Cost:** Cloud APIs are usually billed per token. In a chat application that is used continuously, the cost grows linearly with the number of users and the length of the conversations.
- **Dependency and offline use:** The application does not work without an internet connection or when the service is unavailable. Changes to the provider's model or pricing policy also affect the behaviour of the application outside the user's control.

In recent years, the release of models with openly available weights [4]–[7] and the development of quantization methods that compress these models [8] have made it possible to run models with a few billion parameters on an ordinary laptop. Tools such as Ollama [9] reduce downloading and running such a model locally to a single command. With a locally running model, data never leaves the computer, there is no per-use fee, and the application also works without the internet.

Local models have limitations as well. Small models contain less knowledge than cloud models and can be weaker in languages that are under-represented in their training data, such as Turkish. They can also produce fluent but incorrect answers to questions they do not know; this is called hallucination [10]. In our preliminary test for model selection, none of the six open models answered the question "Türkiye'nin en uzun nehri hangisidir?" (*Which is the longest river in Türkiye?*) correctly, and some models invented river names that do not exist (Section 2.4). This finding is the main reason why we added **retrieval-augmented generation** (RAG) [11], which grounds the model's answer in the user's own documents, to the project.

### 1.2 Objective and scope

The objective of this project is to develop a chat application with Turkish support that runs entirely on the user's computer using an open-source LLM, and to compare different open models on an ordinary laptop in terms of speed and answer quality. The application includes the following features:

- Multi-turn chat with streaming answers,
- Switching between the models installed in Ollama from the interface, and generation settings such as temperature and the maximum number of tokens,
- Ready-made system prompts (personas) and rules for answering in Turkish,
- Persistent storage of the chat history in an SQLite database, and export of chats,
- Uploading PDF and TXT documents, asking questions about them (RAG), and showing the source page on which the answer is based,
- Performance indicators such as time to first token, tokens per second and total time.

Because the project was carried out within a course and in a limited time, the following topics were deliberately left **out of scope**: cloud APIs (OpenAI, etc.), retraining or fine-tuning the models, and a multi-user login system. The target hardware is laptops with 8–16 GB of memory and no separate graphics card (GPU).

### 1.3 Structure of the report

Section 2 summarises the concepts on which the project is based: Transformer-based language models and the open model families used, running models locally with quantization and Ollama, the RAG approach, and the selection of the default model by comparing candidate models. Section 3 describes the system architecture, the technology stack and the components of the application (LLM client, interface, prompts, RAG pipeline, chat history and tests). Section 4 presents the speed and answer-quality comparison of the models, the RAG evaluation and the results of the user test. Section 5 interprets these findings and discusses the limitations of the work. Section 6 summarises the results and gives suggestions for future work.

## 2. Background and Related Work

### 2.1 Large language models and open-source models

Most of today's language models are based on the **Transformer** architecture proposed by Vaswani et al. [1]. A Transformer splits text into small units called tokens (words or parts of words) and computes the relationship of each token to the other tokens with the **self-attention** mechanism. This structure makes it possible to capture dependencies in long texts and to train in parallel. Chat models usually use a decoder-only Transformer. These models are trained to predict the next token of the text they are given, and they generate the answer token by token. Brown et al. showed that when such models are scaled up sufficiently, they can perform new tasks from only a few examples [2]. Because each generated token depends on the previous one, the answer time depends largely on how many tokens the model can generate per second. The "tokens per second" value measured in this project is therefore important.

The maximum number of tokens that a model can take into account at once while generating an answer is called the **context window**. The system prompt, the chat history, the document chunks added by RAG and the model's answer must all fit into this window. In this project the context window was set to 4096 tokens to limit memory use.

Meta's LLaMA models [4] showed that the weights of high-quality models could be shared openly with researchers and led to the rapid growth of the open model ecosystem. The model families evaluated in this project are:

- **Llama 3.2 (Meta):** The small 1B- and 3B-parameter versions of the Llama 3 family [5], designed to run on devices. They have a context window of 128K tokens. Turkish is not among the eight officially supported languages [12].
- **Qwen 2.5 (Alibaba):** A model family offered in sizes from 0.5B to 72B, trained on about 18 trillion tokens and supporting more than 29 languages [6]. It has the broadest multilingual training among the evaluated families.
- **Gemma 2 (Google):** Models of 2B, 9B and 27B parameters derived from Google's Gemini work. The small models were trained with knowledge distillation from a larger model [7].
- **Other candidates:** Mistral 7B [13] and Microsoft's small model Phi-3-mini (3.8B) [14] were also tried for comparison. Phi-3-mini was trained mainly on English data.

That these models are "open" means that their weights can be downloaded and run locally. Their licences, however, differ. For example, the 3B version of Qwen 2.5 is distributed under a research licence that restricts commercial use, while the 7B version is licensed under Apache 2.0 [6]. This difference is not a problem for a course project, but it must be considered before turning the application into a product.

### 2.2 Running LLMs locally

To run a model, its weights must be loaded into memory. Models are usually trained with 16 bits (2 bytes) per parameter. A 3-billion-parameter model therefore needs about 6 GB of memory and a 7-billion-parameter model about 14 GB, which is too much for a laptop with 8 GB of memory. **Quantization** reduces the size of the model by representing the weights with fewer bits (for example 4 bits). The GPTQ work of Frantar et al. showed that large models can be reduced to 3–4 bits without retraining, with only a small loss in accuracy [8].

One of the most widely used tools for local inference is the open-source **llama.cpp** project, which runs models efficiently on ordinary processors and on integrated GPUs such as Apple Silicon [15]. llama.cpp stores quantized models in the single-file **GGUF** format. The 4-bit formats Q4_0 and Q4_K_M use 4.5–5 bits per weight on average. As a result, a 3B-parameter model shrinks to about 2 GB and a 7B-parameter model to about 4.5 GB (see Table 1).

**Ollama** [9] is an open-source tool built on llama.cpp that simplifies downloading, storing and running models. A single command such as `ollama pull qwen2.5:3b` downloads a ready-made quantized model. Ollama provides a REST API on the local computer (by default at `localhost:11434`). Our application talks to the model through this API, so changing the model does not require changing the application code.

On the hardware side, the decisive factor is whether the model and the cache reserved for the context (the KV cache) fit completely into memory. On Apple Silicon processors the CPU and the GPU share the same memory. When the model fits into this memory, all computation is done on the GPU; when it does not, some layers are moved to the CPU and the speed drops significantly. This effect was measured in Section 2.4.

### 2.3 Retrieval-augmented generation (RAG)

Language models only know the information they saw in their training data. They know nothing about the user's own documents (for example an institution's regulations), and their knowledge stops at the training date. Adding this information to the model through retraining is expensive. The **RAG** approach proposed by Lewis et al. [11] instead finds the document chunks relevant to the question with a retrieval step and gives them to the model as context. The model then bases its answer on the given text rather than on the knowledge stored in its parameters. The survey by Gao et al. [16] summarises the RAG pipeline that is widely used today in the following steps:

1. **Chunking:** Documents are split into partially overlapping chunks, small enough that several of them fit into the model's context window together.
2. **Embedding:** Each chunk is converted by an embedding model into a fixed-length numerical vector that represents its meaning. Texts with similar meanings have vectors that are close to each other.
3. **Vector database:** The vectors are stored in a database that supports fast similarity search.
4. **Similarity search:** The user's question is converted into a vector with the same embedding model, and the *k* chunks closest to the question are found (usually with cosine similarity).
5. **Adding context to the prompt:** The retrieved chunks are added to the prompt together with their source information. The model is asked to answer only on the basis of this context and to say so explicitly if the answer is not in the context.

In our project, **nomic-embed-text** [17], which also runs locally with Ollama, was used as the embedding model, and the open-source **ChromaDB** [18], which can persist data to disk, was used as the vector database. In this way the documents never leave the computer either. RAG does not completely eliminate the hallucination problem mentioned in Section 1.1. It does, however, make the answer verifiable, because the user is also shown the document and the page on which the answer is based. The implementation details of the RAG pipeline are given in Section 3.6 and its evaluation in Section 4.4.

### 2.4 Model selection

To choose the default model, six open models were tested on an 8 GB laptop of a team member (Apple M3, 8 GB unified memory, Ollama 0.40.21). All models were run with Ollama's ready-made 4-bit versions under the same conditions: a context window of 4096 tokens, `temperature=0` and at most 400 tokens per answer. After being loaded with a warm-up request, each model was tested in streaming mode with three Turkish questions: a knowledge question, a percentage calculation and a short writing task. The results are summarised in Table 1. Detailed measurements and the raw answers of the models are in `docs/model-secimi.md` in the project repository.

**Table 1:** Properties of the candidate models and their speeds measured on the 8 GB laptop

| Model | Parameters | File size (4-bit) | Context | Memory / where it runs | Tokens/s | First token | Turkish (preliminary test) |
|---|---|---|---|---|---|---|---|
| gemma2:2b | 2.6B | 1.6 GB | 8K | 1.9 GB · 100% GPU | 47.3 | 0.14 s | Good |
| qwen2.5:3b | 3.1B | 1.9 GB | 32K | 2.2 GB · 100% GPU | 40.7 | 0.16 s | Good |
| llama3.2:3b | 3.2B | 2.0 GB | 128K | 2.6 GB · 100% GPU | 35.7 | 0.18 s | Weak |
| phi3:3.8b | 3.8B | 2.2 GB | 4K | 3.9 GB · 100% GPU | 33.2 | 0.43 s | Unusable |
| qwen2.5:7b | 7.6B | 4.7 GB | 32K | 5.2 GB · 88% GPU | 7.9 | 1.32 s | Best |
| mistral:7b | 7.3B | 4.4 GB | 32K | 5.2 GB · 90% GPU | 7.8 | 1.16 s | Fair |

*Tokens/s: median of the three answers. These are first-impression measurements from a single run with three questions. The repeated comparison with blind scoring is given in Section 4.*

Four findings emerged from the preliminary test:

- **Size and speed:** Models of 3B parameters and smaller fitted completely into memory and generated about 36–47 tokens per second, far above human reading speed. For the 7B models, 10–12% of the layers were moved to the CPU and the speed dropped about five-fold to around 8 tokens per second. Loading the 7B models for the first time also took 16–40 seconds.
- **Turkish:** The model with the most fluent Turkish was qwen2.5:7b. Among the models of 3B parameters and smaller, qwen2.5:3b and gemma2:2b stood out. The answers of llama3.2:3b contained meaningless expressions and English words. Phi-3-mini fell into a meaningless loop repeating the same phrase in all three questions. This ranking is consistent with the language support stated in the model cards [6], [12], [14].
- **Reasoning:** All models except Phi-3-mini solved the simple percentage calculation correctly.
- **Knowledge:** No model answered the "longest river in Türkiye" question correctly. Only gemma2:2b gave the river's name (Kızılırmak) correctly, but it got the river's source and mouth wrong. qwen2.5:3b and llama3.2:3b invented river names that do not exist; qwen2.5:7b and mistral:7b said "Fırat" (Euphrates) and also got the source and mouth wrong. Phi-3-mini could not produce a meaningful answer and fell into a loop repeating the same phrase. This result shows that small models cannot be relied on for knowledge questions, which is also the reason for using RAG when answers must be based on documents (Section 2.3).

Based on these results, **qwen2.5:3b was selected as the default model**. In the preliminary test its Turkish was at a similar level to that of gemma2:2b. Three properties were decisive for the choice: it runs entirely on the GPU within 8 GB of memory, its 32K context window (8K for gemma2:2b) leaves enough room for RAG, and it has the broadest multilingual training among the evaluated families [6]. gemma2:2b can be selected in the interface as a lighter and faster option, and llama3.2:3b as a comparison model. Phi-3-mini was eliminated because it was unusable in Turkish, and Mistral 7B because its Turkish was weaker than that of qwen2.5:7b although it ran at the same speed. qwen2.5:7b can be used as a "quality mode" on machines with 16 GB of memory or more.

The blind-scored comparison in Section 4 neither clearly confirmed nor refuted this choice. gemma2:2b was ahead in the mean quality score (3.60 versus 3.28 on a 1–5 scale), especially on logic and general-knowledge questions; this comparison is based on a single rater. qwen2.5:3b, on the other hand, gave better results on Turkish-language and code questions and on the document-based questions scored by two raters (correct-answer rate 89% versus 78%). The speeds of the models are close to each other. Since the core functions of the application are chatting in Turkish and answering from documents, qwen2.5:3b was kept as the default model. gemma2:2b is a lighter option that gives better results on general-knowledge and logic questions.

## References (Sections 1–2)

[1] A. Vaswani, N. Shazeer, N. Parmar, J. Uszkoreit, L. Jones, A. N. Gomez, Ł. Kaiser and I. Polosukhin, "Attention is all you need," in *Advances in Neural Information Processing Systems*, vol. 30, 2017, pp. 5998–6008.

[2] T. Brown et al., "Language models are few-shot learners," in *Advances in Neural Information Processing Systems*, vol. 33, 2020, pp. 1877–1901.

[3] "Kişisel Verilerin Korunması Kanunu" [Personal Data Protection Law], Law No. 6698, *Official Gazette of the Republic of Türkiye*, no. 29677, Apr. 7, 2016.

[4] H. Touvron et al., "LLaMA: Open and efficient foundation language models," arXiv:2302.13971, 2023.

[5] A. Grattafiori et al., "The Llama 3 herd of models," arXiv:2407.21783, 2024.

[6] Qwen Team, "Qwen2.5 technical report," arXiv:2412.15115, 2024.

[7] Gemma Team, "Gemma 2: Improving open language models at a practical size," arXiv:2408.00118, 2024.

[8] E. Frantar, S. Ashkboos, T. Hoefler and D. Alistarh, "GPTQ: Accurate post-training quantization for generative pre-trained transformers," in *International Conference on Learning Representations (ICLR)*, 2023.

[9] Ollama, "Ollama," 2026. [Online]. Available: https://ollama.com [Accessed: Dec. 6, 2026].

[10] Z. Ji et al., "Survey of hallucination in natural language generation," *ACM Computing Surveys*, vol. 55, no. 12, pp. 1–38, 2023.

[11] P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems*, vol. 33, 2020, pp. 9459–9474.

[12] Meta, "Llama 3.2 3B Instruct – Model card," Hugging Face, 2024. [Online]. Available: https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct [Accessed: Dec. 6, 2026].

[13] A. Q. Jiang et al., "Mistral 7B," arXiv:2310.06825, 2023.

[14] M. Abdin et al., "Phi-3 technical report: A highly capable language model locally on your phone," arXiv:2404.14219, 2024.

[15] G. Gerganov et al., "llama.cpp: LLM inference in C/C++," GitHub, 2026. [Online]. Available: https://github.com/ggml-org/llama.cpp [Accessed: Dec. 6, 2026].

[16] Y. Gao et al., "Retrieval-augmented generation for large language models: A survey," arXiv:2312.10997, 2023.

[17] Z. Nussbaum, J. X. Morris, B. Duderstadt and A. Mulyar, "Nomic Embed: Training a reproducible long context text embedder," arXiv:2402.01613, 2024.

[18] Chroma, "Chroma: the open-source AI-native database," 2026. [Online]. Available: https://docs.trychroma.com [Accessed: Dec. 6, 2026].
