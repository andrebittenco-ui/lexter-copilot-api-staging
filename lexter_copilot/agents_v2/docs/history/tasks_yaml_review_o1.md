Certainly! The current layered approach you're using has limitations, especially when dealing with tasks that produce outputs triggering multiple instances of other tasks (similar to the matrix strategy in GitHub Actions). This pattern requires a more dynamic and flexible task scheduling system that can handle dependencies and dynamic task creation efficiently.

Here's a better approach:

### Use an **Asynchronous Task Queue** with **Dynamic Dependency Resolution**

Instead of predefining layers and executing tasks based on those layers, you can model your tasks and their dependencies using a dependency graph and process them asynchronously using an event loop. This approach allows tasks to be scheduled as soon as their dependencies are met and can handle situations where tasks generate new tasks dynamically.

#### Steps to Implement:

1. **Represent Tasks as Coroutines**:

   - Each task should be an `async` function (coroutine) that can `await` other tasks.
   - This allows for asynchronous execution and makes it easier to manage dependencies using `asyncio`.

2. **Use a Dependency Graph**:

   - Build a dependency graph where nodes are tasks, and edges represent dependencies.
   - Use topological sorting to determine the execution order.
   - When a task produces a list of outputs that need to trigger multiple instances of another task, dynamically add these tasks to the graph.

3. **Dynamic Task Scheduling**:

   - As tasks complete, check if any dependent tasks are now ready to run.
   - Use `asyncio.gather` or `asyncio.create_task` to schedule tasks as soon as their dependencies are satisfied.
   - Keep track of running tasks and their completion status.

4. **Handle Dynamic Task Generation**:

   - When a task produces outputs that require spawning new tasks, you can dynamically add new tasks to the event loop.
   - Update the dependency graph accordingly.

5. **Error Handling and Retries**:

   - Implement robust error handling.
   - Use retry mechanisms for tasks that can fail transiently.

6. **Example Implementation**:

Below is a simplified version of how you might implement this:

```python
import asyncio
from collections import defaultdict
from typing import Any, Dict, List, Set

class TaskNode:
    def __init__(self, name, coro, dependencies=None):
        self.name = name
        self.coro = coro  # The async function representing the task
        self.dependencies = dependencies or set()
        self.dependents = set()

async def run_tasks(tasks: Dict[str, TaskNode]):
    # Build dependency mappings
    dependency_map = defaultdict(set)  # Task name -> set of dependent task names
    pending_tasks = set(tasks.keys())
    completed_tasks = set()
    running_tasks = {}
    loop = asyncio.get_event_loop()

    # Identify tasks with no dependencies to start with
    ready_tasks = [task for task in tasks.values() if not task.dependencies]

    async def run_task(task: TaskNode):
        # Wait for dependencies to complete
        for dep_name in task.dependencies:
            while dep_name not in completed_tasks:
                await asyncio.sleep(0.1)  # Polling, consider using events

        # Run the task
        print(f"Starting task {task.name}")
        result = await task.coro()
        # Handle result and possibly spawn new tasks
        # For example, if task produces a list of items to process:
        if isinstance(result, list):
            for i, item in enumerate(result):
                # Create new tasks based on the item
                new_task_name = f"{task.name}_child_{i}"
                new_task = TaskNode(
                    name=new_task_name,
                    coro=create_processing_coro(item),
                    dependencies={task.name},
                )
                tasks[new_task_name] = new_task
                pending_tasks.add(new_task_name)
                ready_tasks.append(new_task)

        # Mark task as completed
        completed_tasks.add(task.name)
        pending_tasks.discard(task.name)
        print(f"Completed task {task.name}")

        # Schedule dependents
        for dependent_name in task.dependents:
            dependent_task = tasks[dependent_name]
            if dependent_task.dependencies <= completed_tasks:
                ready_tasks.append(dependent_task)

    while pending_tasks:
        to_run = [task for task in ready_tasks if task.name not in running_tasks]
        if not to_run:
            await asyncio.sleep(0.1)  # Wait for tasks to complete
            continue
        for task in to_run:
            # Schedule task
            running_tasks[task.name] = asyncio.create_task(run_task(task))
            ready_tasks.remove(task)

    # Wait for all tasks to complete
    await asyncio.gather(*running_tasks.values())
```

In this example:

- **TaskNode** represents a task in the graph.
- **run_tasks** manages the execution, scheduling tasks when their dependencies are met.
- Tasks can dynamically add new tasks to the execution plan.

#### Advantages:

- **Dynamic Task Creation**: Tasks can generate new tasks at runtime, and these are seamlessly integrated into the execution flow.
- **Concurrency**: Tasks that are independent can run concurrently, maximizing resource utilization.
- **Flexibility**: Changes in the task dependencies are automatically handled without needing to predefine layers.
- **Error Handling**: You have finer control over retries and can implement backoff strategies.

### Addressing Your Specific Limitation:

> **When the output of one task is a list that should trigger multiple instances of another task (like matrix in GitHub Actions)**

With the above approach:

- When a task produces a list of items, you can dynamically create new `TaskNode` instances for each item.
- These tasks can be added to the dependency graph with dependencies on the parent task.
- Since the scheduler checks for tasks whose dependencies are met, these dynamically added tasks will be scheduled as soon as their parent task completes.

### Revised Implementation in Your Context:

Given the size of your code, here's how you might integrate this approach:

1. **Refactor `run_task` to be Asynchronous**:

   Make `run_task` an `async` function. This is crucial for leveraging `asyncio`.

   ```python
   async def run_task(self: "Agent", case: case_schemas.LegalCase, task: case_schemas.Task, task_id: int):
       # ... rest of the code ...
   ```

2. **Model Tasks Using TaskNode**:

   Create a class to represent tasks and their dependencies.

   ```python
   class TaskNode:
       def __init__(self, name, task_config):
           self.name = name
           self.task_config = task_config
           self.dependencies = set(task_config.depends_on or [])
           self.children = []
   ```

3. **Dynamic Task Generation**:

   When a task completes and produces a list, dynamically create new TaskNode instances and add them to the task collection.

   ```python
   async def run_task(self: "Agent", case: case_schemas.LegalCase, task_node: TaskNode):
       # ... existing code to run the task ...
       output = await self.execute_task(case, task_node.task_config)
       # Check if output is a list that requires spawning new tasks
       if isinstance(output, list) and task_node.task_config.spawns_new_tasks:
           for i, item in enumerate(output):
               new_task_name = f"{task_node.name}_child_{i}"
               new_task_config = create_task_config_from_item(item)
               new_task_node = TaskNode(name=new_task_name, task_config=new_task_config)
               # Set dependencies if necessary
               new_task_node.dependencies.add(task_node.name)
               tasks[new_task_name] = new_task_node
               # Schedule the new task if dependencies are met
               if new_task_node.dependencies.issubset(completed_tasks):
                   ready_tasks.append(new_task_node)
   ```

4. **Improved Dependency Management**:

   Use sets or dictionaries to track task statuses, dependencies, and ready tasks.

5. **Full Async Execution**:

   - Use `asyncio.create_task` to schedule tasks.
   - Use `await` to ensure tasks are properly awaited and exceptions are handled.

6. **Event Loop Management**:

   Ensure that you're running inside an event loop and that tasks are properly awaited to prevent the program from exiting prematurely.

### Example Code Snippet:

Here's a more detailed code snippet integrating these ideas:

```python
import asyncio
from typing import Dict, Set

class TaskNode:
    def __init__(self, name, task_config, dependencies=None):
        self.name = name
        self.task_config = task_config
        self.dependencies = dependencies or set()
        self.dependents = set()

class TaskScheduler:
    def __init__(self, agent):
        self.agent = agent
        self.tasks = {}  # name -> TaskNode
        self.completed_tasks = set()
        self.running_tasks = {}
        self.ready_tasks = []
        self.task_outputs = {}

    def build_tasks(self):
        # Build initial tasks from agent's task config
        for task_name, task_config in self.agent.tasks_cfg.items():
            task_node = TaskNode(name=task_name, task_config=task_config, dependencies=set(task_config.depends_on))
            self.tasks[task_name] = task_node

        # Build dependency relationships
        for task_node in self.tasks.values():
            for dep_name in task_node.dependencies:
                dep_task = self.tasks.get(dep_name)
                if dep_task:
                    dep_task.dependents.add(task_node.name)

    async def run(self, case):
        self.build_tasks()
        # Initialize ready tasks
        self.ready_tasks = [task for task in self.tasks.values() if not task.dependencies]

        while self.ready_tasks or self.running_tasks:
            # Start ready tasks
            for task_node in list(self.ready_tasks):
                self.ready_tasks.remove(task_node)
                self.running_tasks[task_node.name] = asyncio.create_task(self.execute_task(case, task_node))

            # Wait for any task to complete
            done, _ = await asyncio.wait(self.running_tasks.values(), return_when=asyncio.FIRST_COMPLETED)

            # Process completed tasks
            for task_future in done:
                task_name = [name for name, task in self.running_tasks.items() if task == task_future][0]
                del self.running_tasks[task_name]
                try:
                    output = task_future.result()
                    self.task_outputs[task_name] = output
                    self.completed_tasks.add(task_name)
                    # Schedule dependents
                    task_node = self.tasks[task_name]
                    for dependent_name in task_node.dependents:
                        dep_task_node = self.tasks[dependent_name]
                        if dep_task_node.dependencies.issubset(self.completed_tasks):
                            self.ready_tasks.append(dep_task_node)
                    # Handle dynamic task creation
                    if isinstance(output, list) and task_node.task_config.spawns_new_tasks:
                        for i, item in enumerate(output):
                            new_task_name = f"{task_name}_child_{i}"
                            new_task_config = create_task_config_from_item(item)
                            new_task_node = TaskNode(name=new_task_name, task_config=new_task_config, dependencies={task_name})
                            self.tasks[new_task_name] = new_task_node
                            self.ready_tasks.append(new_task_node)
                except Exception as e:
                    print(f"Task {task_name} failed with exception: {e}")
                    # Handle failure (retry logic can be implemented here)

    async def execute_task(self, case, task_node: TaskNode):
        # Extract the task configuration
        task = task_node.task_config
        # Prepare inputs, possibly using outputs of dependencies
        task_inputs = prepare_task_inputs(case, task, self.task_outputs)
        # Run the task
        output = await self.agent.run_task(case, task, task_id=task_node.name)
        return output
```

### Benefits of This Approach:

- **Scalability**: Handles complex dependency graphs efficiently.
- **Dynamic Task Handling**: Supports tasks that generate new tasks at runtime.
- **Asynchronous Execution**: Leverages `asyncio` for concurrent task execution without blocking threads.
- **Resource Optimization**: By not predefining execution layers, tasks can be scheduled as soon as they're ready.
- **Simplified Dependency Management**: Each task knows its dependencies, and the scheduler manages execution accordingly.

### Considerations:

- **Event Loop Complexity**: Managing an event loop can add complexity. Ensure that all async functions are properly awaited.
- **Error Propagation**: Decide how to handle failures. Should a failed task halt the entire process, or can certain tasks fail independently?
- **Testing**: Thoroughly test the new implementation to ensure it handles all cases, especially dynamic task creation.

### Recap:

- Transition from a layered approach to an asynchronous, dependency-driven execution model.
- Model tasks and dependencies explicitly, allowing for dynamic task scheduling.
- Use `asyncio` for efficient, non-blocking concurrent execution.
- This approach aligns more closely with event-driven architectures and can handle more complex task execution patterns.

### Final Thoughts:

By adopting this strategy, your task execution framework becomes more robust and flexible, capable of handling complex use cases where tasks may need to spawn additional tasks based on their outputs. This mirrors patterns in advanced task schedulers and workflow engines, offering a scalable solution for your asynchronous task execution needs.

Let me know if you need further clarification or assistance with implementing this approach!
