# ASTU Document Chatbot — RAG Assistant

A local, file-grounded chatbot starter project. Upload your study materials and ask questions in normal language. The application retrieves relevant passages from your files, generates an answer from those passages when a Gemini API key is configured, and shows source references (file name and page/slide/sheet where available).

## What it includes

- **Document Q&A (RAG):** LlamaIndex retrieves relevant chunks from uploaded files before answering.
- **Persistent local vector database:** ChromaDB stores embeddings on your computer, so documents remain indexed after restarting the app.
- **Local embeddings:** `sentence-transformers/all-MiniLM-L6-v2` creates embeddings locally. The embedding model is downloaded the first time you index a document.
- **Grounded answers and source references:** answers are instructed to use retrieved excerpts only and cite them as `[1]`, `[2]`, etc.
- **File management:** upload multiple files, list indexed files, and remove a file and its indexed chunks.
- **Supported formats:** PDF, DOCX, TXT, Markdown, CSV, PPTX, and XLSX.
- **Professional chat interface:** ChatGPT-inspired layout with user messages on the right and assistant messages on the left, a responsive design, typing indicator, and a multiline composer.
- **Friendly small talk:** greetings, thanks, and farewells receive polite responses without running RAG or using Gemini tokens.
- **Conversation tools:** new chat, recent conversations during the current browser session, clear conversation, suggested prompts, and Markdown export.
- **Document workspace:** multi-file upload, indexing status, indexed-file list, and document removal.
- **Grounded answers:** source expanders show file names, page/location information, and retrieved excerpts.
- **Two interfaces:** a Streamlit chat UI and a FastAPI backend with interactive API docs at `/docs`.
- **Safe-by-default local development:** upload type/size checks, filename-safe storage, no API key committed to Git.

## Project structure

```text
astu-document-chatbot/
├── backend/
│   ├── app.py                # FastAPI routes
│   ├── config.py             # Environment settings and directories
│   ├── document_loader.py    # Text extraction for supported formats
│   ├── document_store.py     # Uploaded-file manifest
│   ├── rag.py                # LlamaIndex + Chroma retrieval and answering
│   └── schemas.py            # API request/response models
├── frontend/
│   └── app.py                # Streamlit chat interface
├── data/
│   ├── uploads/              # Uploaded source files (created automatically)
│   └── chroma/               # Persistent vector database (created automatically)
├── tests/
│   └── test_document_loader.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 1. Requirements

- Windows 10/11, macOS, or Linux
- Python **3.11 or 3.12** recommended
- VS Code
- Internet connection for the first package installation and first embedding-model download

The embedding model runs locally after it has been downloaded. A Gemini API key is optional: without it, the app still searches your documents and returns the best matching passages; with it, Gemini generates a natural-language answer grounded in those passages. Gemini API usage is subject to Google AI Studio rate limits and any applicable billing.

## 2. Open the project in VS Code

1. Extract the ZIP file.
2. In VS Code, choose **File → Open Folder**.
3. Select the extracted `astu-document-chatbot` folder.
4. Open **Terminal → New Terminal**. Make sure the terminal is in the project root (the folder containing `requirements.txt`).

## 3. Create a virtual environment

Run these commands in the VS Code terminal on Windows PowerShell:

```powershell
py --list
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks environment activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

On macOS/Linux, use:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Configure the environment

Create your local `.env` file:

```powershell
Copy-Item .env.example .env
```

Open `.env`. For generated answers, paste your own API key after `GEMINI_API_KEY=`. Keep the key private and never commit `.env` to GitHub. Leave it blank to use retrieval-only mode.

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
```

You can leave all other defaults unchanged for your first run.

## 5. Start the backend

In **Terminal 1**, from the project root with `.venv` activated:

```powershell
uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

Check the backend at:

- Health: http://127.0.0.1:8000/health
- API documentation: http://127.0.0.1:8000/docs

Keep this terminal running.

## 6. Start the chatbot interface

Open **Terminal 2** in VS Code. Activate the same virtual environment, then run:

```powershell
.venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

Open the local address shown in the terminal, usually http://localhost:8501.

## 7. Use the chatbot

1. In the left sidebar, select one or more PDF/DOCX/TXT/MD/CSV/PPTX/XLSX files.
2. Click **Upload and index files**.
3. Wait for the indexing result. The first indexing operation can take longer because the embedding model must be downloaded.
4. Ask a question in the chat box, such as: *“Summarize the main ideas in Chapter 1.”*
5. Messages from you appear on the right; assistant answers appear on the left.
6. Expand **Sources used** under an answer to inspect the passages and page/slide/sheet references.
7. Use **New chat**, recent conversations, **Clear this conversation**, or **Export conversation (.md)** in the sidebar. Recent chat history is scoped to the current Streamlit browser session.
8. Use the indexed-file list in the sidebar to remove a document and its indexed vectors.

The chatbot only has access to the documents you upload into this local application. It does not automatically access your whole computer or the internet.

## How it works (RAG pipeline)

1. **Upload:** FastAPI receives and validates the file.
2. **Extract:** the loader extracts text, preserving PDF page, PowerPoint slide, or Excel sheet information where possible.
3. **Chunk:** LlamaIndex splits extracted text into overlapping chunks.
4. **Embed:** the local Hugging Face embedding model converts each chunk into a vector.
5. **Store:** ChromaDB saves vectors and metadata under `data/chroma/`.
6. **Retrieve:** the user's question is embedded and the most relevant chunks are retrieved.
7. **Answer:** when a Gemini key is configured, the model writes an answer using only the retrieved excerpts. Otherwise, the app displays the retrieved evidence directly.
8. **Cite:** the UI displays the source file and location for every returned passage.

## Important notes and limitations

- **Scanned PDFs:** this version extracts selectable text from PDFs. A scanned PDF that contains only page images needs OCR and may return little or no text. OCR is not included in this starter build.
- **Languages:** the default `all-MiniLM-L6-v2` embedding model is a compact general-purpose model that works best for English. For Amharic or multilingual collections, change `EMBEDDING_MODEL` in `.env` to a multilingual embedding model and re-index your files. All documents must be re-indexed after changing the embedding model because vector dimensions/semantics can differ.
- **Local storage:** uploaded source files and the Chroma database are stored inside `data/`. Deleting an indexed file through the sidebar also removes its stored file and indexed chunks.
- **Privacy:** the local embedding step stays on your computer. If you configure a Gemini key, the question, conversation history, and retrieved text excerpts are sent to Google Gemini to generate the answer. Do not upload confidential material unless you are permitted to process it that way.
- **Development server:** this project is configured for local learning and development. Before exposing it to other people or the public internet, add authentication, authorization, HTTPS, rate limits, and stronger operational controls.
- **Chat history:** recent conversations are stored in Streamlit session state and are not a permanent user account/history database. They disappear when the Streamlit session is reset or ends.
- **UI alignment:** the right-side user message styling uses a modern CSS `:has()` selector against Streamlit's chat container. If a future Streamlit release changes its rendered DOM, the message alignment CSS may need adjustment; the chat itself still functions.
- **Persistence:** do not manually edit or delete files inside `data/chroma/` while the backend is running.

## Troubleshooting

**`py` or `python` is not recognized**  
Install Python 3.11 or 3.12 and enable the option to add Python to PATH. Restart VS Code after installation. Run `py --list` to see the versions detected by the Python launcher.

**`Activate.ps1 cannot be loaded`**  
Use the Command Prompt activation command shown above, or adjust your PowerShell execution policy according to your organization's device rules.

**`ModuleNotFoundError`**  
Confirm that `.venv` is activated in that terminal, then run `pip install -r requirements.txt` again.

**The UI says it cannot connect to the backend**  
Make sure Terminal 1 is still running and that `http://127.0.0.1:8000/health` opens in your browser.

**The first upload takes a long time**  
The local embedding model may need to download once. Keep the internet connection active until the download completes.

**The chatbot returns no useful passages**  
Try a more specific question, make sure the file contains selectable text, and confirm that the document appears in the sidebar's indexed-file list.

**Gemini answer generation fails**  
Check that `GEMINI_API_KEY` in `.env` is valid, that the configured Gemini model is available to your API key, and that you have not exceeded the applicable rate limits. You can leave the key blank to use retrieval-only mode.

## Friendly conversation handling

Standalone greetings such as `hi`, `hello`, `good morning`, `how are you`, `thank you`, and `goodbye` are answered by a small local rule set in `backend/conversation.py`. This path does not call Gemini or search the vector database. A mixed request such as `Hello, explain supervised learning` continues through the normal document-grounded RAG route. Extend the phrase rules in that module if you want additional greetings or languages.

## Run the basic tests

With the virtual environment activated:

```powershell
python -m pytest -q
```

## Main technologies

- [LlamaIndex](https://developers.llamaindex.ai/python/)
- [ChromaDB](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Streamlit](https://docs.streamlit.io/)
- [Gemini API documentation](https://ai.google.dev/gemini-api/docs)
