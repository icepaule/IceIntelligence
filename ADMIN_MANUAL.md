# IceIntelligence - Administrator Manual

This manual is intended for system administrators and advanced users who are responsible for the setup, maintenance, and configuration of the IceIntelligence platform.

## Table of Contents

1.  [System Architecture Overview](#1-system-architecture-overview)
2.  [Installation and Setup](#2-installation-and-setup)
3.  [Configuration](#3-configuration)
4.  [Maintenance and Operations](#4-maintenance-and-operations)
5.  [Troubleshooting](#5-troubleshooting)

---

### 1. System Architecture Overview

IceIntelligence consists of several key Python components orchestrated by a FastAPI web server:

-   **`main.py`:** The main entry point of the application. It initializes and runs the FastAPI server, exposing the API endpoints for task management.
-   **`task_controller.py`:** Manages the lifecycle of tasks. It maintains a queue of submitted tasks and assigns them to available workers.
-   **`task_worker.py`:** The component responsible for executing tasks. It initializes and manages the various "tools" (RAG system, Internet Search, etc.) and calls them based on the assigned task.
-   **`rag_system.py`:** The heart of the internal knowledge base. It handles:
    -   Loading documents (`.txt`, `.pdf`) from the `/data` directory.
    -   Chunking documents into smaller pieces.
    -   Generating embeddings using a local Ollama model (`nomic-embed-text` by default).
    -   Storing and retrieving these embeddings from a local ChromaDB vector store located at `/chroma_db`.
    -   Answering questions by combining retrieved document chunks with a query for a powerful LLM (`llama3` by default).
-   **`internet_search.py`:** A secure module for performing web searches. It uses DuckDuckGo to find relevant URLs and scrapes the text content, which is then passed to the LLM. The LLM itself never directly accesses the internet.
-   **`paperless_integration.py`:** Handles all communication with the Paperless-NGX API, including fetching document data and updating metadata (title, tags, etc.).
-   **`models.py`:** Defines the Pydantic data models for tasks and task results.

### 2. Installation and Setup

For a fresh installation on a new system, follow the detailed instructions in the main `README.md` file. This covers prerequisites (Python, Git, Ollama), cloning the repository, setting up the Python virtual environment, and installing dependencies.

### 3. Configuration

All configuration is managed through the `.env` file in the project's root directory.

-   **`OLLAMA_HOST`**: The URL of your Ollama server. Defaults to `http://localhost:11434`.
-   **`OLLAMA_LLM_MODEL`**: The primary Ollama model for generation tasks (e.g., answering questions, summarizing). Example: `llama3.1:8b`.
-   **`OLLAMA_EMBEDDING_MODEL`**: The Ollama model used for creating embeddings for the RAG system. It is highly recommended to use a dedicated embedding model. Example: `nomic-embed-text:latest`.
-   **`PAPERLESS_URL`**: The URL of your Paperless-NGX instance.
-   **`PAPERLESS_API_TOKEN`**: Your secret API token from Paperless-NGX. **This is a sensitive value and must be protected.**

**Important:** Before running the application, ensure you have downloaded the Ollama models specified in your `.env` file:
```bash
ollama run <your_llm_model>
ollama run <your_embedding_model>
```

### 4. Maintenance and Operations

#### 4.1. Running as a Service (Production)

For production use, you should run the FastAPI application with a process manager like `systemd` to ensure it runs automatically on boot and restarts if it fails.

1.  **Create a systemd service file:**
    ```bash
    sudo nano /etc/systemd/system/iceintelligence.service
    ```

2.  **Add the following content**, adjusting paths and user as necessary:
    ```ini
    [Unit]
    Description=IceIntelligence AI Orchestration Service
    After=network.target

    [Service]
    User=your_user # The user that owns the IceIntelligence directory
    Group=your_user_group
    WorkingDirectory=/path/to/IceIntelligence
    ExecStart=/path/to/IceIntelligence/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
    Restart=always
    RestartSec=3

    [Install]
    WantedBy=multi-user.target
    ```

3.  **Enable and start the service:**
    ```bash
    sudo systemctl daemon-reload
    sudo systemctl enable iceintelligence.service
    sudo systemctl start iceintelligence.service
    sudo systemctl status iceintelligence.service # To check the status
    ```

#### 4.2. Re-indexing RAG Documents

Whenever you add, remove, or update documents in the `/data` directory, you must re-index them for the RAG system to be aware of the changes.

You can trigger re-indexing by sending a `POST` request to the `/tasks/` endpoint with the following body:

```json
{
  "name": "index_documents",
  "description": "Scheduled re-indexing of documents."
}
```

This can be automated with a `cron` job that sends this `curl` request periodically.

#### 4.3. Backing Up

The most critical data to back up are:

1.  **Your private documents:** The `/data` directory.
2.  **The RAG vector store:** The `/chroma_db` directory. This contains the embeddings of your documents. If you lose it, you can regenerate it by re-indexing, but this can be time-consuming for large document collections.
3.  **Your configuration:** The `.env` file (store this securely).

### 5. Troubleshooting

-   **`Failed to initialize NVML: Driver/library version mismatch` error:** This indicates an issue with your NVIDIA drivers. A system reboot (`sudo reboot`) usually resolves this after a driver update. If not, a full re-installation of the NVIDIA drivers may be required.
-   **`git push` fails with "pack exceeds maximum allowed size":** This means you have accidentally committed a large directory, most likely the `venv` virtual environment. Ensure `venv/` is listed in your `.gitignore` file, then run `git rm --cached -r venv` and `git commit --amend --no-edit` to fix the commit before trying to push again.
-   **Paperless-NGX tasks fail:**
    -   Verify that your `PAPERLESS_URL` and `PAPERLESS_API_TOKEN` are correct in the `.env` file.
    -   Check that the Paperless-NGX instance is reachable from the IceIntelligence server.
    -   Ensure your API token has the necessary read/write permissions.
-   **Ollama tasks fail:**
    -   Confirm that the Ollama service is running (`sudo systemctl status ollama`).
    -   Ensure the models specified in your `.env` file have been downloaded (`ollama list`).
    -   Check the logs of the IceIntelligence application for specific error messages from Ollama.
