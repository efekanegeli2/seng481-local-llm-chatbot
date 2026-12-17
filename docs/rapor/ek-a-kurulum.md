# Appendix A. Installation and Running

This appendix summarises the steps needed to install and run the application on a new computer. The detailed guide and common errors are in `docs/KURULUM.md` and `README.md` in the project repository.

## A.1 Requirements

- **Hardware:** at least 8 GB of RAM and 7 GB of free disk space. A graphics card is not required; without one, Ollama runs on the CPU, but answers arrive more slowly.
- **Operating system:** Windows 10 22H2 or later, a current macOS or 64-bit Linux.
- **Software:** Python 3.10 or later, Git and Ollama.

## A.2 Ollama and the models

Ollama is downloaded from https://ollama.com/download and installed. The setup script is then run in the project folder:

```
bash scripts/setup.sh                                          # macOS / Linux
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1     # Windows
```

The script checks that the Ollama server is running and that there is enough free disk space, downloads the four models used by the application (`qwen2.5:3b`, `gemma2:2b`, `llama3.2:3b` and the embedding model `nomic-embed-text`, about 5.8 GB in total) and runs a short Turkish test with the default model. The models can also be downloaded manually: `ollama pull qwen2.5:3b`.

## A.3 Running the application

```
git clone https://github.com/efekanegeli2/seng481-local-llm-chatbot.git
cd seng481-local-llm-chatbot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/main.py
```

The application opens in the browser at http://localhost:8501. The chat history is stored in `data/chat_history.db` and the document index in the `chroma_db/` folder; both stay on the user's computer.

## A.4 Settings and tests

The application runs with default values without any settings file. The model name, Ollama address, temperature, maximum answer length and context length can be changed by copying `config.example.yaml` to `config.yaml` or with environment variables (e.g. `CHATBOT_MODEL=gemma2:2b`). The order of precedence is the defaults, `config.yaml`, `.env` and the environment variables in the terminal; the last one wins.

The automated tests are run with the `pytest` command in the project folder. The tests do not require an Ollama server or downloaded models; Ollama, the embedding model and ChromaDB are replaced by fake objects.

## A.5 Common problems

| Symptom | Solution |
|---|---|
| "Ollama'ya bağlanılamadı" (*Could not connect to Ollama*) error in the interface | Open the Ollama application; on Linux run `ollama serve`. |
| `model "…" not found` | The model has not been downloaded: `ollama pull <model-name>`. |
| The `ollama` command is not recognised | Open a new terminal after the installation. |
| Answers are very slow | Check with `ollama ps` whether the model runs on the graphics card or the CPU; try a smaller model (`gemma2:2b`). |
