from collections import deque
import asyncio
import uuid
from typing import Dict, Deque, Optional
from models import Task, TaskResult
from task_worker import TaskWorker

class TaskController:
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.task_queue: Deque[Task] = deque()
        self.workers: Dict[str, TaskWorker] = {}
        self.results: Dict[str, TaskResult] = {}
        self.task_monitor_task: Optional[asyncio.Task] = None

    def add_worker(self, worker: TaskWorker):
        self.workers[worker.worker_id] = worker
        print(f"Worker {worker.worker_id} added to controller.")

    def submit_task(self, name: str, description: Optional[str] = None) -> Task:
        task = Task(name=name, description=description)
        self.tasks[task.id] = task
        self.task_queue.append(task)
        print(f"Task '{task.name}' (ID: {task.id}) submitted and added to queue.")
        return task

    async def _monitor_tasks(self):
        while True:
            if self.task_queue and self.workers:
                task = self.task_queue.popleft()
                worker_id = list(self.workers.keys())[0] # Simple round-robin or load balancing can be added here
                worker = self.workers[worker_id]
                self.tasks[task.id].status = "in_progress"
                print(f"Task '{task.name}' (ID: {task.id}) assigned to worker {worker.worker_id}.")
                # In a real scenario, this would be a more robust worker assignment/pooling
                result = await worker.process_task(task)
                self.tasks[task.id].status = result.status
                self.tasks[task.id].result = result.result
                self.tasks[task.id].error = result.error
                self.results[task.id] = result
                print(f"Task '{task.name}' (ID: {task.id}) completed with status: {result.status}")
            await asyncio.sleep(0.1) # Prevent busy-waiting

    def start_monitoring(self):
        if self.task_monitor_task is None or self.task_monitor_task.done():
            self.task_monitor_task = asyncio.create_task(self._monitor_tasks())
            print("Task monitoring started.")
        else:
            print("Task monitoring is already running.")

    def stop_monitoring(self):
        if self.task_monitor_task:
            self.task_monitor_task.cancel()
            self.task_monitor_task = None
            print("Task monitoring stopped.")

    def get_task_status(self, task_id: str) -> Optional[Task]:
        return self.tasks.get(task_id)

    def get_task_result(self, task_id: str) -> Optional[TaskResult]:
        return self.results.get(task_id)

if __name__ == "__main__":
    async def main():
        controller = TaskController()
        worker1 = TaskWorker("worker-alpha")
        worker1.register_task_handler("research", lambda t: f"Alpha worker researched: {t.description}")
        worker1.register_task_handler("classify_document", lambda t: f"Alpha worker classified: {t.description}")
        controller.add_worker(worker1)

        controller.start_monitoring()

        task_r1 = controller.submit_task("research", "quantum computing security")
        task_c1 = controller.submit_task("classify_document", "tax_return_2023.pdf")
        task_r2 = controller.submit_task("research", "new zero-day exploits")

        print(f"Submitted Task 1 ID: {task_r1.id}")
        print(f"Submitted Task 2 ID: {task_c1.id}")
        print(f"Submitted Task 3 ID: {task_r2.id}")

        await asyncio.sleep(5) # Allow tasks to process

        print("
--- Task Status after 5 seconds ---")
        print(f"Task 1 Status: {controller.get_task_status(task_r1.id).status}")
        print(f"Task 1 Result: {controller.get_task_status(task_r1.id).result}")
        print(f"Task 2 Status: {controller.get_task_status(task_c1.id).status}")
        print(f"Task 2 Result: {controller.get_task_status(task_c1.id).result}")
        print(f"Task 3 Status: {controller.get_task_status(task_r2.id).status}")
        print(f"Task 3 Result: {controller.get_task_status(task_r2.id).result}")

        controller.stop_monitoring()

    asyncio.run(main())
