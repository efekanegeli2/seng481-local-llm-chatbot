# 3. System Architecture and Implementation

This section explains the components of the developed application, the data flow between them and the reasons behind the design decisions. The user interface of the application is in Turkish; interface labels are therefore given in Turkish with their English meaning.

## 3.1 Overall architecture

The application consists of three layers that run on a single computer: the user interface, the Python modules that contain the application logic, and the local services and data stores used by these modules. The components and the data flow between them are shown in Figure 1. Because the LLM runs locally on Ollama, in the default installation the user's messages and uploaded documents are not sent to any external service to generate answers. Once the models have been downloaded, generating answers does not require an internet connection.

![System architecture](../figures/mimari_en.png)

**Figure 1:** System architecture and data flow between the components

The application has two modes:

- **Free chat:** The user's message is combined with the system prompt and the previous messages. The resulting message list is trimmed to fit into the context window and sent to the model. The answer is written to the screen as it is generated.
- **Chat with documents:** The text chunks closest to the question are retrieved from the vector database and given to the model together with the question. Below the answer, the document it is based on and, for PDF files, the page number are shown. This mode uses the RAG approach.

In both modes, every successful question–answer pair is saved to an SQLite database. The responsibilities of the modules are summarised in Table 2.

**Table 2:** Application modules and their responsibilities

| Module | Responsibility |
|---|---|
| `app/main.py` | Page layout, chat flow, list of previous chats |
| `app/sidebar.py` | Model, persona and generation settings in the sidebar |
| `app/stop.py` | Stopping answer generation, keeping the partial answer |
| `app/llm_client.py` | Communication with Ollama, streaming answers, embeddings, error translation |
| `app/history.py` | Token estimation, fitting into the context window, summarisation |
| `app/prompts.py` | System prompts, personas, RAG template |
| `app/rag/` | Reading and chunking documents (`loader.py`), indexing (`indexer.py`), search and answers with sources (`retriever.py`), follow-up questions (`questions.py`), document interface (`ui.py`) |
| `app/storage.py` | Storing chats in SQLite |
| `app/export.py` | Exporting a chat as Markdown and JSON |
| `app/metrics.py` | Measuring time to first token, total time and tokens per second |
| `app/config.py` | Reading and validating settings |

The architecture places a single gateway between the models and the application: no module calls Ollama directly, and all requests go through `llm_client.py`. Error handling and performance measurement are thus gathered in one place, and replacing Ollama with a fake client in tests becomes easy.

## 3.2 Technology stack

Three criteria guided the choice of technologies: running locally, being usable on a laptop with 8 GB of memory, and allowing a six-person team to set up and develop the project in a short time. The choices and their reasons are given in Table 3.

**Table 3:** Technologies used and the reasons for choosing them

| Technology | Purpose | Reason for choice |
|---|---|---|
| Ollama [1] | Downloading and running models | Runs on macOS, Windows and Linux; serves chat and embedding models through the same local HTTP interface |
| `qwen2.5:3b` | Default chat model | Runs entirely on the GPU within 8 GB of memory; balanced speed and Turkish quality in the preliminary test (Section 2.4) |
| `nomic-embed-text` [2] | Converting text chunks and questions into vectors | Runs with Ollama; at about 270 MB it can be used alongside the chat model |
| Streamlit [3] | Web interface | The interface is written in Python; chat components and streaming output are built in |
| ChromaDB [4] | Vector database | Writes to disk without a separate server; stores the chunk text and metadata together with the vector |
| SQLite [5] | Chat history | Needs no server or installation; ships with Python and supports transactions |
| pypdf [6] | Extracting text from PDF files | Pure Python; returns text page by page, so the source page can be shown |
| pytest [7] | Automated tests | Simple syntax and a test infrastructure suited to temporary databases |

No ready-made framework such as LangChain was used for the RAG pipeline. Because the required steps are limited, chunking, search and source display were written directly, which keeps the behaviour of each step controllable and testable on its own.

## 3.3 LLM client and context management

**Streaming answers.** The `LLMClient` class returns the answer either at once (`chat`) or in pieces (`stream_chat`). The interface uses the second method, so the user can start reading without waiting for the whole answer. When the stream ends, the answer text, the token counts, the load time and the time to first token are collected in the same result object. The measurements shown below the answers and the speed measurements in the model comparison experiment (Section 4) are based on the same definitions.

**Error translation.** Errors coming from Ollama and from the network layer are translated into clear, application-specific errors. If Ollama is not running, the command `ollama serve` is suggested; if the model is not installed, `ollama pull <model>`; a timeout is reported with a separate message. Because all these errors derive from a common base class (`LLMError`), the interface catches a single error type and continues without crashing.

**Context window.** A language model does not remember previous messages by itself; the conversation is sent again with every request. Because the number of tokens the model can process is limited, long conversations have to be trimmed. In the application the context window is 4096 tokens by default. Of these, 1024 tokens are reserved for the answer and the remaining 3072 tokens are used for messages. While trimming, `history.py` applies the following rules:

1. The system prompt is always kept.
2. The user's last message is always kept.
3. Earlier messages are added from the newest to the oldest until the budget is used up.
4. The trimmed conversation does not start with an assistant answer, so the order of roles is preserved.

When trimming happens, a short note is shown to the user. If the last message alone exceeds the budget, the request is not sent and the user is asked to write a shorter message.

**Token estimation.** The number of tokens is estimated from the length of the text. The common rule "4 characters = 1 token" turned out to be inadequate for Turkish: measurements with `qwen2.5:3b` gave about 3.1 characters per token for Turkish texts and about 2.0 for short Turkish messages. To avoid overflowing the context, 2.5 characters per token are used in the estimate, and a fixed allowance is added per message and per request.

**Summarisation.** A summarisation function that turns the information in the trimmed messages into short bullet points was also developed. Because it requires an additional model call, it is not enabled in the interface; in the current version the trimmed messages are not sent to the model.

## 3.4 User interface

The interface was developed with Streamlit as a single page. The sidebar contains the chat mode selection, the "Yeni sohbet" (*New chat*) button, the model and behaviour settings, the previous chats and the buttons for exporting the open chat. The main area contains the messages and the message input box. The free-chat screen is shown in Figure 2. In the example, the model used two pieces of information given in an earlier message to answer the next question.

![Free-chat screen](../figures/arayuz-sohbet.png)

**Figure 2:** Free-chat screen and the settings in the sidebar (the interface is in Turkish)

Below each answer, the model name, total time, generation speed, time to first token and number of tokens are shown. If the model was loaded into memory for that request, the load time is added as well, which explains the delay of the first message to the user.

Streamlit re-runs the page's code on every interaction. The open chat is therefore kept in the session state (`st.session_state`). The histories of free chat and chat with documents are separate and do not mix when the mode is changed.

In error situations the application keeps running and tells the user what they can do. If the model returns an error or an empty answer, that question–answer pair is not added to the history. If the history database cannot be accessed, a warning is shown and the chat can continue without being saved.

**Settings.** The following choices can be made in the "Model ve davranış ayarları" (*Model and behaviour settings*) section of the sidebar:

- **Model:** The chat models installed in Ollama are listed; embedding models are excluded.
- **Persona and custom system prompt:** Shown only in free chat (Section 3.5).
- **Temperature:** The model's own default can be used, or a value between 0 and 2 can be chosen. In chat with documents the default value is 0.
- **Maximum answer length:** Chosen between 64 tokens and half of the context window.

The choices do not clear the chat and take effect from the next message. If Ollama is not running or no model is installed, the page still opens and shows what needs to be done.

**Stopping an answer.** While an answer is being generated, a "Durdur" (*Stop*) button is shown. When it is pressed, the text received so far stays in the chat and a note below it says that the answer was stopped. If the user switches to another chat while an answer is being generated, the partial answer is saved to the chat in which the question was asked.

## 3.5 System prompts and personas

The system prompt determines the model's role and answer format. Four personas are defined in `prompts.py`:

- **General Assistant** (*Genel Asistan*): Gives short and direct answers.
- **Course Assistant** (*Ders Asistanı*): Explains the topic under the headings definition, example and check question.
- **Code Helper** (*Kod Yardımcısı*): Gives a code block first, followed by a short explanation.
- **Turkish Teacher** (*Türkçe Öğretmeni*): Corrects spelling and grammar mistakes in a sentence and explains the rule.

Three common rules are added to all personas: always answer in Turkish, keep the answer short, and do not make up things that are unknown. These rules were written to reduce the tendencies seen in small models during the preliminary tests: switching to another language, writing at length and making things up.

Prompt versions were compared with small experiments. When six questions were asked three times each for the Code Helper, the position of the format rule changed the result considerably: with the rule inside the role description, 5 of 18 answers contained a code block; with the rule at the end of the prompt, 8; and with the rule at the very beginning, 12. The rule was therefore moved to the beginning. For the Turkish Teacher, none of the tried versions achieved more than 5 of the 13 expected corrections or preservations. This suggests that the problem lies more in the limits of a 3-billion-parameter model than in the prompt. Because the sample is small, these numbers were used only to compare prompt versions.

The persona is selected in the sidebar; the default is General Assistant. The user can also write their own system prompt; if this field is filled in, the written text is used instead of the persona and the common rules are not added. When the persona is changed, the chat history is kept and the new system prompt is applied from the next message. Chat with documents uses its own template, so the persona has no effect in that mode.

## 3.6 Chat with documents (RAG pipeline)

Small language models can give made-up answers, especially to knowledge questions specific to Türkiye (Section 2.4). The chat-with-documents mode aims to reduce this problem by grounding the answer in a document uploaded by the user. The pipeline has two stages: indexing the document and answering the question.

**Indexing.** A PDF or TXT file uploaded by the user goes through the following steps:

1. **Reading:** The text is extracted page by page; words split at line ends and extra spaces are repaired. A clear error is given for PDFs that contain no text (scanned documents) or are password-protected.
2. **Chunking:** Each page is split into chunks of at most 800 characters. The cut point is searched for in the 500–800-character range at a paragraph, sentence, line and word boundary, in that order. Consecutive chunks overlap by about 100 characters, which reduces the chance of losing information that falls on a boundary. In PDF files chunks do not cross page boundaries, so every chunk has a single page number. TXT files have no page information, so only the file name is shown as the source.
3. **Embedding:** The chunks are converted into vectors with `nomic-embed-text`. Because the model expects different prefixes for document and query texts [2], the prefix `search_document:` is added to chunks and `search_query:` to questions.
4. **Storage:** The vectors are written to ChromaDB together with the chunk text, the file name and, if available, the page number. The SHA-256 hash of the file content is also stored. If the same file is uploaded again, it is not indexed again; if different content is uploaded under the same name, the old chunks are replaced with the new ones.

**Answering.** The question is converted into a vector and the four closest chunks by cosine similarity are retrieved. If the chunks do not fit into the context window, the least similar ones are removed. The remaining chunks and the question are placed into a template that tells the model to use only the given context. The question and the instruction are written after the context so that the model does not overlook them after a long context. This order is a design choice; it was not compared with other orders by measurement. To keep answers consistent, the temperature is set to 0 unless the user chooses another value. Previous questions and answers are not sent to the model. Only short follow-up questions without a subject, such as "Kaç gün?" (*How many days?*), are recognised with specific patterns and combined with the topic of the last open question; search and answering are then done with this combined question.

If the answer is not in the context, the model is asked to write "Bu bilgi dokümanda bulunamadı." (*This information was not found in the document.*). Using a similarity threshold for this decision was also tried. However, because unrelated questions received similarities of 0.65–0.68 and related questions 0.68–0.82, no threshold could reliably separate the two groups, and the decision was left to the instruction in the template.

**Source display.** Showing all four chunks sent to the model as sources would also list pages unrelated to the answer. Instead, each chunk is scored by how many of the words and numbers that appear in the answer but not in the question it contains. The chunk with the highest score is selected as the main source; if several chunks have the same score, all of them are selected, and those from the same page are shown as a single source. If no chunk matches, the chunk most similar to the question is used. Because of Turkish suffixes, only the first five letters of words are compared. If no answer was found, no source is shown. Figure 3 shows both cases together: the first question was answered on the basis of page 2 of the document, while for the second piece of information, which is not in the document, the "not found" answer was given. The document used is a fictional library regulation prepared for testing.

![Chat-with-documents screen](../figures/arayuz-rag.png)

**Figure 3:** Chat-with-documents screen, source display and information not found in the document (the interface is in Turkish)

## 3.7 Configuration and chat history

**Configuration.** The model name, Ollama address, temperature, maximum number of tokens, context length and data paths are managed through `config.py`. The application runs with default values without any settings file. Values are read in order from the defaults, `config.yaml`, the `.env` file and environment variables; if the same setting is defined in more than one place, the later source wins. Invalid values and unknown setting names in `config.yaml` are reported at start-up with a clear error. Personal settings files are not added to version control.

**Chat history.** Chats are stored in two SQLite tables: the `conversations` table holds the title, mode and time information, and the `messages` table holds the role, content, performance measurements and sources. A question and its answer are written in the same transaction; if an error occurs while writing, neither is saved. When a chat is deleted, its messages are deleted as well. The chat title is generated from the first user message and can be changed later. When the application is restarted, an earlier chat can be opened from the sidebar and continued where it was left off.

Because Streamlit can run code in different threads, no database connection is shared; each operation opens its own connection.

**Export.** The open chat can be downloaded as a Markdown or JSON file from the "Dışa aktar" (*Export*) section of the sidebar. The beginning of the file contains the chat title, the model, the chat mode and the export time; for free chat the persona and for saved chats the start time are added as well. The messages follow in order, together with the performance measurements of the answers and, in chat with documents, the sources they are based on. The system prompt is not included in the file. The Markdown file is meant for reading and the JSON file for processing with other programs.

## 3.8 Testing approach

The application is verified with automated tests written with pytest. When this section was written, the project contained 335 tests and all of them passed. The tests fall into three groups:

- **Unit tests:** Context trimming, chunking, prompt construction, reading settings, error translation, export and measurement calculations are tested in isolation.
- **Data-layer tests:** SQLite and ChromaDB are run with temporary folders created for each test. Saving, deleting and reopening are thus verified without touching the user's real data.
- **Interface tests:** With Streamlit's `AppTest` tool, sending messages, showing errors and reopening, renaming and deleting chats are tested without opening a browser.

In the tests, fake objects that return predefined answers are used instead of Ollama. The tests therefore finish quickly without downloading models and without being affected by the variable answers of the model. This approach does not measure the answer quality of the model; quality and speed are evaluated separately in experiments with the real models (Section 4).

Development was carried out on GitHub with a separate branch and pull request for each task.

## References for this section

[1] Ollama, "Ollama," 2026. [Online]. Available: https://ollama.com [Accessed: Dec. 6, 2026].

[2] Nomic AI, "nomic-embed-text-v1.5," Hugging Face. [Online]. Available: https://huggingface.co/nomic-ai/nomic-embed-text-v1.5 [Accessed: Dec. 6, 2026].

[3] Streamlit, "Streamlit documentation." [Online]. Available: https://docs.streamlit.io [Accessed: Dec. 6, 2026].

[4] Chroma, "Chroma documentation." [Online]. Available: https://docs.trychroma.com [Accessed: Dec. 6, 2026].

[5] SQLite, "About SQLite." [Online]. Available: https://www.sqlite.org/about.html [Accessed: Dec. 6, 2026].

[6] pypdf, "pypdf documentation." [Online]. Available: https://pypdf.readthedocs.io [Accessed: Dec. 6, 2026].

[7] pytest, "pytest documentation." [Online]. Available: https://docs.pytest.org [Accessed: Dec. 6, 2026].
