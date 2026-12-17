# 4. Experiments and Results

This section presents the experiment in which three open-source models that can be used in the application were compared in terms of speed and answer quality, the evaluation of the chat-with-documents (RAG) mode, and the results of the user test. All prompts and evaluation questions were in Turkish; quoted model outputs are given in Turkish with their English translation.

## 4.1 Experimental setup

**Hardware and software.** All measurements were made on the same computer: an Intel Core i7-12650H processor, 15.7 GB of RAM, an NVIDIA GeForce RTX 3060 Laptop GPU with 6 GB of memory, Windows 10 and Ollama 0.40.21 [1]. During the measurements the computer was plugged in and no other model was loaded in the background. The hardware information was recorded automatically during the experiment (`eval/results/donanim.json`).

**Models.** The three models identified as candidates in the preliminary evaluation in Section 2.4 were compared: the default model `qwen2.5:3b`, the lightweight alternative `gemma2:2b` and the comparison model `llama3.2:3b`. All three were run through Ollama in their 4-bit quantized versions and fitted completely into the graphics card's memory (1.8–2.4 GB).

**Question set.** A 36-question set was prepared by the team for the evaluation (`eval/questions.jsonl`). The questions are divided into five categories: general knowledge (7), Turkish grammar and expression (7), logic and mathematics (7), code (6) and document-specific questions (9). An expected answer and an evaluation note for the rater were written for each question. The model comparison used the 27 questions other than the document-specific ones; the 9 document-specific questions were reserved for the RAG evaluation (Section 4.4).

**Settings.** To make the comparison fair, all models were run with the same settings: `temperature=0`, `seed=42`, at most 512 answer tokens and the same system prompt ("Sen yardımsever bir asistansın. Türkçe, doğru ve net cevap ver." – *You are a helpful assistant. Answer in Turkish, correctly and clearly.*). A temperature of zero ensures that the same answer is produced for the same question in every run, so the scored answers are reproducible.

**Speed measurement.** Speed was measured with the `app/metrics.py` module, which uses the same definitions as the values shown in the application's interface:

- **Time to first token:** the time from sending the request until the first part of the answer arrives,
- **Total time:** the time needed to generate the whole answer,
- **Generation speed:** the number of tokens generated per second (tokens/s).

Because loading the model into memory slows down the first request, each model was warmed up with a question that is not in the question set before the measurement, and this warm-up was not recorded. Because Ollama answers an identical prompt faster from its cache, the model was unloaded from memory before each measurement round. To avoid the influence of spikes in individual measurements, the median was used instead of the mean. The experiment was run automatically with `eval/run_eval.py`, and 3 models × 27 questions = 81 answers were recorded.

**Quality scoring.** The answers were scored from 1 to 5 in three dimensions according to the rubric defined by the team (`eval/puanlama.md`):

- **Accuracy:** correctness of the information and completeness of the answer,
- **Fluency:** the answer is understandable, well organised and of the requested length,
- **Turkish:** no spelling or grammar mistakes and no mixing in of another language.

The quality score of an answer is the mean of these three scores. Scoring was blind: model names were hidden and the answers to the same question were evaluated in random order. Initially it was planned that each answer would be scored by at least two people, but in the model comparison all 81 answers were evaluated by a single rater from the project team. For this reason, inter-rater agreement could not be calculated for the model comparison (Section 5.2). The RAG evaluation (Section 4.4), on the other hand, involved two raters.

## 4.2 Speed results

The medians of the speed measurements of the three models are given in Table 1, and the generation speed and time to first token in Figure 1.

**Table 1:** Speed comparison of the models (27 questions, median values)

| Model | First token (s) | Tokens/s | Total time (s) | Answer length (tokens) | Answers cut at 512 tokens | Memory (GB) |
|---|---|---|---|---|---|---|
| qwen2.5:3b | 0.031 | 103.6 | 0.65 | 65 | 0 | 2.01 |
| llama3.2:3b | 0.032 | 102.4 | 0.87 | 76 | 4 | 2.39 |
| gemma2:2b | 0.046 | 101.8 | 0.92 | 89 | 1 | 1.79 |

![Generation speed and time to first token of the models](../figures/hiz_en.png)

**Figure 1:** Generation speed (tokens/s) and time to first token (s) of the models, median values

On the measured hardware there is no clear difference in speed between the three models. Generation speeds are in the range of 102–104 tokens/s (a difference of less than 2%), and times to first token are below 0.05 seconds. At these speeds a typical answer of about 100 tokens is completed in less than a second; all three models therefore answer instantly from the user's point of view.

The differences in total time come from the length of the answers rather than the speed of the model. `qwen2.5:3b` gave the shortest answers (median 65 tokens) and was the fastest model in total time. `gemma2:2b` was the slowest in total time because it produced the longest answers (median 89 tokens). Generation speed also drops somewhat as answers get longer: for code answers longer than 200 tokens, `llama3.2:3b` dropped to 91–97 and `gemma2:2b` to 96–100 tokens/s. Four answers of `llama3.2:3b` reached the 512-token limit and were cut off; one of them is a one-sentence spelling question (`turkce-05`), which suggests that the model fell into a self-repeating loop. Because this is a quality problem rather than a speed problem, it is discussed in Section 4.3.

## 4.3 Answer quality

The mean scores of the models on the three criteria are shown in Table 2, the quality scores by category in Figure 2, and the trade-off between speed and quality in Figure 3.

**Table 2:** Mean quality scores of the models (1–5)

| Model | Accuracy | Fluency | Turkish | Quality (mean) |
|---|---|---|---|---|
| gemma2:2b | 3.41 | 3.67 | 3.74 | **3.60** |
| qwen2.5:3b | 2.81 | 3.63 | 3.41 | 3.28 |
| llama3.2:3b | 2.85 | 2.96 | 3.00 | 2.94 |

*27 questions × 3 models = 81 answers, one rater.*

![Answer quality by category](../figures/kalite_kategori_en.png)

**Figure 2:** Mean quality score by category

![Speed and quality trade-off](../figures/hiz_kalite_en.png)

**Figure 3:** Generation speed and mean quality score of the models

`gemma2:2b` received the highest mean quality score (3.60). The difference lies mostly in accuracy: 59% of the answers of `gemma2:2b` received 4 or 5 points for accuracy, compared with 41% for `qwen2.5:3b` and 30% for `llama3.2:3b`. `gemma2:2b` stood out especially on logic questions (4.24), and on code questions it gave results similar to `qwen2.5:3b` (3.89 and 3.94). `qwen2.5:3b` is close to `gemma2:2b` in fluency (3.63), but it made mistakes more often on knowledge and logic questions.

Across categories, the weakest area for all three models is Turkish grammar (mean 2.59; 3.46–3.57 in the other categories). No model answered the questions on the meaning of an idiom (`turkce-02`) and the spelling of "her şey / birçok" (`turkce-05`) correctly. No model solved the two "trick" questions in the logic category either (`mantik-06`: the pen and the eraser, `mantik-07`: machines and parts); on the pen-and-eraser question all three models gave the common wrong answer of 10 TL. On the other hand, simple knowledge, percentage calculation and basic code questions (`genel-03`, `mantik-01`, `mantik-02`, `kod-01`, `kod-02`) were answered correctly by all three models.

Two types of error stand out:

- **Repetition loop:** In 5 of the 81 answers the model repeated the same phrase over and over until the 512-token limit (Table 1); four of these belong to `llama3.2:3b` and one to `gemma2:2b`. For example, on the one-line spelling question (`turkce-05`) the model repeated the phrase "sözcüklerinin before'inde (önce) kullanıldıklarında" (a broken Turkish phrase with the English word "before" mixed in) until the answer was cut off.
- **English mixed in:** Almost all answers in which English words and Turkish suffixes were mixed into the sentence, such as "calculated edilir", "themselves'inde" and "list comprehension within", belong to `llama3.2:3b` (15 answers); the other two models showed only the occasional technical term (e.g. "slicing"). This is the main reason why this model has the lowest Turkish score.

## 4.4 RAG evaluation

**Retrieval test.** Before the evaluation, it was checked with the embedding model used in the application (`nomic-embed-text`) whether the document index finds the right text chunks. The fictional library regulation (`eval/docs/ornek_kutuphane_yonergesi.pdf`, 4 pages) was split into 8 chunks and indexed, and two questions were asked (Table 3).

**Table 3:** Acceptance test of the document index

| Question | Most similar chunk | Expected page | Similarity |
|---|---|---|---|
| Kitabı geç getirirsem ne kadar ceza öderim? (*How much is the fine if I return a book late?*) | p. 3, "a late fee of 2.5 TL per day" | 3 ✓ | 0.70 |
| Lisans öğrencileri en fazla kaç kitap alabilir? (*How many books can undergraduates borrow at most?*) | p. 2, "at most 6 books for 21 days" | 2 ✓ | 0.73 |

In both questions the chunk containing the answer came first. However, the similarity scores of the unrelated chunks were also in the range of 0.68–0.69, so the difference between the right chunk and the others is small. For this reason no fixed similarity threshold was used in the application, and the four most similar chunks are given to the model (Section 3).

**RAG on versus off.** The nine document-specific questions in the question set were asked to the three models once without the document (RAG off) and once in the chat-with-documents mode (RAG on), giving 54 answers. The answers to seven of the questions are in the document and the answers to two are not; for these two the expected behaviour is to say that the information was not found. Two team members scored the answers for accuracy (1–5) and hallucination (yes/no) without seeing the model name or the RAG condition. Answers with a mean accuracy of at least 4 across the two raters were counted as correct.

In the raw scores, the accuracy correlation between the two raters is 0.64, and for 70% of the answers the difference is at most 1 point; for hallucination the same decision was made for 87% of the answers (Cohen's kappa 0.74). Because one of the raters stated that they had used 4 as the highest score, these scores were converted to 5 (correlation 0.67); then common rules were applied and the remaining differences were resolved by consensus. The results are based on the scores after consensus; all changes are recorded in `eval/puanlama_rag/README.md`. The fluency and Turkish criteria asked in the form are not reported because the agreement on them was very low.

**Table 4:** Correct-answer and hallucination rates with RAG on and off (9 questions per model and condition)

| Model | Correct, RAG off | Correct, RAG on | Hallucination, RAG off | Hallucination, RAG on | Correct source page | Wrong "not found" |
|---|---|---|---|---|---|---|
| qwen2.5:3b | 11% | **89%** | 78% | 0% | 71% | 14% |
| gemma2:2b | 11% | 78% | 44% | 0% | 71% | 29% |
| llama3.2:3b | 0% | 67% | 100% | 11% | 86% | 14% |

*The last two columns were calculated only with RAG on, over the 7 questions whose answers are in the document.*

![Correct-answer and hallucination rates with RAG on and off](../figures/rag_en.png)

**Figure 4:** Correct-answer and hallucination rates with RAG on and off

RAG clearly increased the correct-answer rate of all three models and almost eliminated hallucination (Table 4, Figure 4). With RAG off, no model correctly answered a question whose answer is in the document; the 11% rate of `qwen2.5:3b` and `gemma2:2b` comes from each of them saying "I don't know" instead of making something up on one question whose answer is not in the document either. For example, to the question "Selvi Kütüphanesi'nin müdürü kimdir?" (*Who is the director of the Selvi Library?*), `llama3.2:3b` with RAG off gave a made-up answer starting "Selim I. Sultan'dan sonra Selanik'te bulunan Selvi Kütüphanesi'nin müdürü…" (*The director of the Selvi Library in Thessaloniki after Sultan Selim I…*), while with RAG on it said "Bu bilgi dokümanda bulunamadı." (*This information was not found in the document.*). With RAG on, none of the three models made up information on either of the two questions whose answers are not in the document.

The retrieval step brought the required pages for all seven questions whose answers are in the document. The remaining errors with RAG on therefore come not from retrieval but from how the model uses the retrieved text. The most frequent error is saying "not found" although the information is in the document (14–29%); this occurred on questions that require a calculation (`rag-04`) or combining information from two pages (`rag-07`). In the only hallucination flagged with RAG on, `llama3.2:3b` stated that a loan period could be extended although the document says that it cannot (`rag-03`).

## 4.5 User test

The application was tested with four participants from outside the team. The participants performed the free-chat, model-switching and chat-with-documents tasks and then filled in a Google Forms questionnaire. The fifth response in the form was an internal pilot and was excluded from the results. The results are based on the participants' own statements; the device and application version were not recorded in the form.

**Table 5:** Task completion in the user test (4 participants)

| Task | Without help | With help | Not completed |
|---|---|---|---|
| Free chat | 3 | 1 | 0 |
| Model switching | 1 | 1 | 2 |
| Chat with documents | 3 | 1 | 0 |

All participants completed the free-chat and chat-with-documents tasks, while two could not complete model switching (Table 5). On a 1–5 scale, ease of use received a mean score of 3.75 (median 4), perceived response speed 3.50 (median 4) and response quality 2.75 (median 2.5). That the lowest score is for response quality is consistent with the findings in Section 4.3.

The problems reported in the open-ended responses and the actions taken are as follows:

- **The model selector could not be found:** At the time of the test there was no model selection in the interface. Model, persona, temperature and answer-length settings were later added to the sidebar.
- **Short follow-up questions were not linked to the previous question:** In chat with documents, questions such as "Kaç gün?" (*How many days?*) are now searched together with the topic of the previous question.
- **There was a wait of about 3 seconds before each answer:** The delay was found to be caused by the resolution of the `localhost` address on Windows. After the address was changed to `127.0.0.1`, the time to first token measured by the team, with the model in memory, dropped from about 2.3 seconds to 0.24 seconds.
- **"Not found" for information that is in the document, wrong calculations and mixed languages:** These were considered limitations of small models and were not addressed (Sections 4.3 and 4.4).

Not making up an answer for information that is not in the document was viewed positively. The user test was not repeated after the fixes.

# 5. Discussion and Limitations

## 5.1 Interpretation of the findings

**Speed does not decide the choice.** On a laptop with a graphics card, all three models generated more than 100 tokens per second and started answering almost instantly. On this hardware the choice of model is determined not by speed but by answer quality and Turkish performance. The preliminary measurements on another computer of the team (Section 2.4), however, show that speed varies greatly with the computer: on that computer with 8 GB of unified memory the same models ran at 36–47 tokens/s. 7B-parameter models become several times slower on such machines because they do not fit into memory.

**Answer length and instruction following.** The cut-off answers and the differences in answer length show that small models follow the instruction "give a short and clear answer" to different degrees. `qwen2.5:3b` gave the shortest answers and none of its answers reached the limit, whereas `llama3.2:3b` could fall into a repetition loop even on a simple question.

**Default model.** The speed results do not contradict `qwen2.5:3b`, which was chosen as the default model in Section 2.4: it has the shortest total time and none of its answers was cut off. In quality, however, `gemma2:2b` is ahead (3.60 versus 3.28), and the difference lies mainly in accuracy. On the other hand, `qwen2.5:3b` is ahead by small margins in the Turkish-language (2.81 versus 2.62) and code (3.94 versus 3.89) categories, and more clearly on the document-based questions (89% versus 78% correct answers). Since the core functions of the application are chatting in Turkish and chatting with documents, `qwen2.5:3b` was kept as the default model. Because the differences are small, the sample is narrow and the quality scores are based on a single rater, this decision does not imply a definite superiority; `gemma2:2b` can be selected in the interface as an option that gives better results on general-knowledge and logic questions.

**Contribution of RAG.** In the preliminary test in Section 2.4, none of the six models answered the "longest river in Türkiye" question correctly, and some produced river names that do not exist. This tendency of small models to hallucinate on knowledge questions is the main motivation for the RAG mode, in which the answer is grounded in a document. The results in Section 4.4 support this motivation: with RAG, the correct-answer rate rose from 0–11% to 67–89%, and the hallucination rate fell from 44–100% to 0–11%. In return, the models are sometimes overly cautious and may also say "not found" for information that is in the document. For an information source, an incomplete answer is less harmful than a wrong answer without a source, so this is an acceptable trade-off.

## 5.2 Limitations

- **Single computer.** The speed measurements in Section 4 were made on a single computer with a graphics card; the results cannot be directly generalised to computers without a graphics card or with less memory.
- **Sensitivity to measurement conditions.** When the same experiment was repeated with the computer running on battery and with applications open in the background, generation speeds dropped by 17–47%. The reported values were measured with the computer plugged in and no other model loaded in the background; in everyday use the speed may be lower.
- **Small question set.** The comparison was made with 27 questions; 6–7 questions per category is too few to reliably distinguish differences between categories.
- **Number of raters.** The quality scores in the model comparison are based on a single rater, so inter-rater agreement could not be measured.
- **Scope of the RAG evaluation.** The RAG evaluation was carried out with nine questions, a single fictional document and a single run; a change in one answer changes a rate by 11 percentage points. Some scores were later changed through common rules and consensus.
- **Scope of the user test.** Four people took part in the user test and the results are based on their own statements; the test was not repeated after the fixes.
- **Subjective scoring.** The quality scores are based on human judgement. Blind scoring and a common rubric reduce subjectivity but do not eliminate it.
- **Single run.** Each question was asked once with `temperature=0`; the behaviour of the models at other temperatures and the variability of the answers were not measured.
- **Model size.** Only models with 2–3 billion parameters were compared. Larger models may give better results in Turkish but are not practical on the target hardware.
- **Licence.** The default model `qwen2.5:3b` is distributed under the Qwen Research License, which restricts commercial use. This is not a problem for a course project; a model with a different licence would be needed for a product.

## References for this section

[1] Ollama, "Ollama," 2026. [Online]. Available: https://ollama.com [Accessed: Dec. 7, 2026].
