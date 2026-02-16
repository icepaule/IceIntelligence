import asyncio
from models import Task, TaskResult
from typing import Callable, Dict, Any
from rag_system import RAGSystem
from internet_search import InternetSearch
from paperless_integration import PaperlessIntegration # Import PaperlessIntegration
import json # Added for JSON parsing in example

class TaskWorker:
    def __init__(self, worker_id: str):
        self.worker_id = worker_id
        self.task_handlers: Dict[str, Callable[[Task], Any]] = {}
        self.rag_system = RAGSystem()
        self.internet_search = InternetSearch()
        self.paperless_integration = PaperlessIntegration() # Initialize PaperlessIntegration

    def register_task_handler(self, task_name: str, handler: Callable[[Task], Any]):
        self.task_handlers[task_name] = handler

    async def process_task(self, task: Task) -> TaskResult:
        print(f"Worker {self.worker_id} processing task: {task.name} (ID: {task.id})")
        if task.name in self.task_handlers:
            try:
                # Handlers that need specific instances
                if task.name == "research":
                    result = await self.task_handlers[task.name](task, self.rag_system, self.internet_search)
                elif task.name == "index_documents":
                    result = await self.task_handlers[task.name](task, self.rag_system)
                elif task.name == "classify_paperless_document": # New handler name for clarity
                    result = await self.task_handlers[task.name](task, self.paperless_integration, self.rag_system)
                else:
                    result = self.task_handlers[task.name](task)

                print(f"Worker {self.worker_id} finished task: {task.name} (ID: {task.id}) with result: {result}")
                return TaskResult(task_id=task.id, status="completed", result=result)
            except Exception as e:
                print(f"Worker {self.worker_id} failed task: {task.name} (ID: {task.id}) with error: {e}")
                return TaskResult(task_id=task.id, status="failed", error=str(e))
        else:
            error_msg = f"No handler registered for task name: {task.name}"
            print(f"Worker {self.worker_id} failed task: {task.name} (ID: {task.id}) with error: {error_msg}")
            return TaskResult(task_id=task.id, status="failed", error=error_msg)

# Research task handler combining Internet Search and RAG
async def research_task_handler(task: Task, rag_system: RAGSystem, internet_search: InternetSearch):
    if not task.description:
        return "No research query provided."

    print(f"Performing internet search for: {task.description}")
    internet_content = await asyncio.to_thread(internet_search.search_and_summarize, task.description)

    combined_query = f"Based on the following internet search results and any relevant internal documents, answer the question: {task.description}\n\nInternet Search Results:\n{internet_content}\n\nAnswer:"
    
    answer = await asyncio.to_thread(rag_system.ask, combined_query)
    return answer

# Document indexing task handler
async def index_documents_handler(task: Task, rag_system: RAGSystem):
    data_dir = "./data" # Assuming documents are in the ./data directory
    print(f"Indexing documents in {data_dir}...")
    documents = rag_system.load_documents(data_dir)
    if not documents:
        return "No new documents found to index."
    chunks = rag_system.chunk_documents(documents)
    await asyncio.to_thread(rag_system.index_documents, chunks)
    return f"Successfully indexed {len(chunks)} document chunks from {len(documents)} documents."

# Paperless-NGX classification and tagging task handler
async def classify_paperless_document_handler(task: Task, paperless_integration: PaperlessIntegration, rag_system: RAGSystem):
    if not task.description:
        return "No document ID provided for classification."
    try:
        document_id = int(task.description) # Assuming description is the document ID
        result = await asyncio.to_thread(paperless_integration.classify_and_tag_document, document_id, rag_system)
        return json.dumps(result, indent=2)
    except ValueError:
        return f"Invalid document ID: {task.description}. Must be an integer."
    except Exception as e:
        return f"Failed to classify and tag Paperless-NGX document {task.description}: {e}"


if __name__ == "__main__":
    import os
    async def main():
        worker = TaskWorker("worker-1")
        worker.register_task_handler("research", research_task_handler)
        worker.register_task_handler("classify_paperless_document", classify_paperless_document_handler) # Updated handler registration
        worker.register_task_handler("index_documents", index_documents_handler)

        # First, index some dummy documents
        dummy_doc_path = "./data/cybersecurity_overview.txt"
        os.makedirs("./data", exist_ok=True)
        with open(dummy_doc_path, "w") as f:
            f.write("Cybersecurity is the practice of protecting systems, networks, and programs from digital attacks. These cyberattacks are usually aimed at accessing, changing, or destroying sensitive information; extorting money from users; or interrupting normal business processes. Implementing strong passwords, multi-factor authentication, and regular software updates are crucial. Phishing is a common social engineering technique used by attackers.")
        
        print("Indexing documents...")
        index_task = Task(name="index_documents", description="Index all documents in ./data")
        index_result = await worker.process_task(index_task)
        print(f"Index Task Result: {index_result.model_dump_json(indent=2)}")

        # Now, perform a research task
        test_task_research = Task(name="research", description="What are the latest zero-day exploits?")
        # test_task_classify = Task(name="classify_paperless_document", description="1") # Assuming doc ID 1 exists in Paperless

        result_research = await worker.process_task(test_task_research)
        # result_classify = await worker.process_task(test_task_classify) # Commented out for now as it requires a live Paperless instance

        print(f"Research Task Result: {result_research.model_dump_json(indent=2)}")
        # print(f"Classification Task Result: {result_classify.model_dump_json(indent=2)}")

        # Clean up dummy document
        os.remove(dummy_doc_path)

    asyncio.run(main())
