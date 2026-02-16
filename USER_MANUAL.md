# IceIntelligence - User Manual

This manual provides instructions for end-users on how to interact with the IceIntelligence API for day-to-day tasks.

## Accessing the API

The primary way to interact with the API is through its web interface, which you can access at:

`http://<your_server_ip>:8000/docs`

This interface provides a comprehensive list of all available API endpoints, their parameters, and allows you to execute tasks directly from your browser.

## Core Tasks

### 1. Performing Research

This task allows you to ask questions on any topic. The system will perform a secure internet search and cross-reference the results with your private documents (stored in the RAG system) to provide a comprehensive and context-aware answer.

**How to use:**

1.  Navigate to the `POST /tasks/` endpoint in the API documentation.
2.  In the request body, provide the following JSON:
    ```json
    {
      "name": "research",
      "description": "Your research question goes here. For example: What are the latest mitigation strategies for ransomware attacks?"
    }
    ```
3.  Execute the request. You will receive a task ID in response.
4.  Use the `GET /tasks/{task_id}` and `GET /tasks/{task_id}/result` endpoints to check the status and retrieve the result of your research task.

### 2. Classifying and Tagging Paperless-NGX Documents

This task automates the organization of your documents in Paperless-NGX. By providing a document ID, the system will read the document's content, and use the LLM to suggest a new title, document type, and a set of relevant tags, then automatically apply them in Paperless-NGX.

**How to use:**

1.  Identify the ID of the document you want to classify in your Paperless-NGX instance.
2.  Navigate to the `POST /tasks/` endpoint in the API documentation.
3.  In the request body, provide the following JSON, replacing `"123"` with your document's ID:
    ```json
    {
      "name": "classify_paperless_document",
      "description": "123"
    }
    ```
4.  Execute the request. The system will process the document in the background.
5.  Check your Paperless-NGX instance to see the updated document metadata. You can also check the task result via the API to see a summary of the changes.

### 3. Checking Task Status and Results

Every time you submit a task, you will receive a response containing the task's `id`. You can use this ID to monitor the task's progress.

-   **Check Status:** Use the `GET /tasks/{task_id}` endpoint. This will show you if the task is `pending`, `in_progress`, `completed`, or `failed`.
-   **Get Result:** Once a task is `completed`, use the `GET /tasks/{task_id}/result` endpoint to view the output of the task (e.g., the research answer, or the summary of the Paperless-NGX update).

## Example Workflow: Classifying a New Invoice

1.  You scan and upload a new invoice to Paperless-NGX. Let's say its ID is `456`.
2.  You submit a classification task to IceIntelligence with the following request body:
    ```json
    {
      "name": "classify_paperless_document",
      "description": "456"
    }
    ```
3.  IceIntelligence fetches the document content, sends it to the local LLM, and gets back a suggested title like "Invoice from TechCorp - March 2024", a document type of "Rechnung" (Invoice), and tags like "TechCorp", "Invoice", "2024", "IT-Services".
4.  The system then updates the document in Paperless-NGX with this new information automatically.

This manual provides a basic overview. For more advanced usage or troubleshooting, please refer to the `ADMIN_MANUAL.md` or the main `README.md`.
