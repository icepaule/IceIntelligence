import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import asyncio
import uuid

from models import Task, TaskResult
from task_controller import TaskController
from task_worker import TaskWorker, example_research_task_handler, example_classification_task_handler

# Load environment variables from .env file
load_dotenv()

app = FastAPI(
    title="IceIntelligence API",
    description="API for managing and orchestrating AI tasks.",
    version="0.1.0",
)

# Initialize TaskController and TaskWorker(s)
controller = TaskController()
worker_id = os.getenv("WORKER_ID", f"worker-{uuid.uuid4().hex[:8]}")
worker = TaskWorker(worker_id)

# Register example task handlers
worker.register_task_handler("research", example_research_task_handler)
worker.register_task_handler("classify_document", example_classification_task_handler)
controller.add_worker(worker)


@app.on_event("startup")
async def startup_event():
    controller.start_monitoring()
    print("IceIntelligence API started. Task monitoring initiated.")

@app.on_event("shutdown")
async def shutdown_event():
    controller.stop_monitoring()
    print("IceIntelligence API shut down. Task monitoring stopped.")

class SubmitTaskRequest(BaseModel):
    name: str
    description: Optional[str] = None

@app.post("/tasks/", response_model=Task, status_code=202)
async def submit_task(request: SubmitTaskRequest):
    """
    Submits a new task to the controller.
    """
    task = controller.submit_task(request.name, request.description)
    return task

@app.get("/tasks/{task_id}", response_model=Task)
async def get_task_status(task_id: str):
    """
    Retrieves the current status of a task.
    """
    task = controller.get_task_status(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.get("/tasks/{task_id}/result", response_model=TaskResult)
async def get_task_result(task_id: str):
    """
    Retrieves the result of a completed task.
    """
    result = controller.get_task_result(task_id)
    if not result:
        # Check if task exists but isn't completed yet
        task = controller.get_task_status(task_id)
        if task:
            raise HTTPException(status_code=202, detail=f"Task {task.status}. Result not yet available.")
        raise HTTPException(status_code=404, detail="Task or result not found")
    return result

@app.get("/health")
async def health_check():
    """
    Checks the health of the API.
    """
    return {"status": "ok", "message": "IceIntelligence API is running"}

if __name__ == "__main__":
    # Example of how to run Uvicorn programmatically
    # For production, use 'uvicorn main:app --host 0.0.0.0 --port 8000'
    uvicorn.run(app, host="0.0.0.0", port=8000)
