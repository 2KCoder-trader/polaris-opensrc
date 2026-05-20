import json
from datetime import datetime, timedelta, time
import webhook
from typing import Optional
from zoneinfo import ZoneInfo

# Task will have the following components:
# id - unique identifier
# description/title - brief description of the task
# due_date - when the task is due (optional)


# Looks for nested task based on path

def get_parent_level(path, tasks):
    ids = [int(p) for p in path.split(".") if p]
    if not ids:
        return False, None

    # Navigate down to the parent level of the target
    parent_level = tasks
    parent_task = None
    for id_ in ids[:-1]:
        parent_task = next((t for t in parent_level if t.get("id") == id_), None)
        if parent_task is None:
            return False, None
        parent_level = parent_task.get("sub-tasks", [])

    # The final ID in the path is the one we’ll reorder
    target_id = ids[-1]
    index = next((i for i, t in enumerate(parent_level) if t.get("id") == target_id), None)
    if index is None:
        return False, None
    return parent_level, index

# Read task list

def read_task_list():
    """
    PURPOSE
      Load the persisted task list from disk.

    RETURNS
      list[dict]: The tasks loaded from "task_list.json". Each task dict is expected to contain
        keys like: "id", "task", "creation_date", "start_date", "due_date", "pre_req".

    SIDE EFFECTS
      - Reads "task_list.json" from the current working directory.

    ERROR NOTES
      - Raises FileNotFoundError if "task_list.json" does not exist.
      - Raises json.JSONDecodeError if the file content is not valid JSON.

    CONTRACT
      - The file schema matches what the rest of the task helpers expect.
    """
    return json.load(open("task_list.json", "r"))

# Creates a raw task

def create_raw_task(task, category, tasks):
    new_id = max([t["id"] for t in tasks]) + 1 if tasks else 1
    new_task = {
        "id": new_id,
        "task": task,
        "category": category
    }
    return new_task


# Add a task to the task list based on path

def add_task(task_description: str, path: Optional[str] = None) -> bool:
    """
    PURPOSE
      Add a new sub-task under the task located at `path`.

    PARAMETERS
      task_description : str
        Text for the new task.
      path : str | None
        Dot-separated path (e.g., "0.5") to the parent task.

    RETURNS
      bool : True if added successfully, False otherwise.

    SIDE EFFECTS
      - Reads and writes "task_list.json".
      - Creates a "sub-tasks" list if missing and sets category to "project".
    """
    tasks = read_task_list()
    if path:
      parent_level, index = get_parent_level(path, tasks)
      if parent_level is False:
          return False
      if "sub-tasks" not in parent_level[index]:
          parent_level[index]["sub-tasks"] = []
          parent_level[index]["category"] = "project"
      new_task = create_raw_task(task_description, "general", parent_level[index]["sub-tasks"])
      parent_level[index]["sub-tasks"].append(new_task)
    else:
      new_task = create_raw_task(task_description, "general", tasks)
      tasks.append(new_task)
    with open("task_list.json", "w") as f:
        json.dump(tasks, f, indent=4)
    return True

# Modify a task's description based on path

def modify_task(task_path: str, new_description: str) -> bool:
    """
    PURPOSE
      Update the text of a task identified by `task_path`.

    PARAMETERS
      task_path : str
        Dot-separated path (e.g., "0.5.9") to the target task.
      new_description : str
        New description to set.

    RETURNS
      bool : True if modified successfully, False otherwise.

    SIDE EFFECTS
      - Updates and rewrites "task_list.json".
    """
    tasks = read_task_list()
    parent_level, index = get_parent_level(task_path, tasks)
    if parent_level is False:
        return False
    parent_level[index]["task"] = new_description
    with open("task_list.json", "w") as f:
        json.dump(tasks, f, indent=4)
    return True

# updates a certain task that's goal is to track that the user has completed atleast 10 tasks
completion_id = 0

def automated_task_update(num_tasks: int):
    global completion_id
    tasks = read_task_list()
    # look for automated goal task
    
    if completion_id == 0:
      for i , t in enumerate(tasks):
        if "Complete at least" in t["task"]:
          completion_id = t["id"]
          break
    if completion_id == 0:
      return
    daily_quest_count = t["task"][17:]
    daily_quest_count = daily_quest_count[:-24].strip()
    daily_quest_count = int(daily_quest_count)
    daily_quest_count = daily_quest_count - num_tasks
    if daily_quest_count <= 0:
      completion_id = 0
      remove_task([f"{completion_id}"], False)
      return
    modified_task_str = f"Complete at least {daily_quest_count} tasks from the task list"
    modify_task( str(completion_id) , modified_task_str)

# Get all children tasks of a task
def get_task_subtree(path):
    """
    Returns:
      subtree_task: the dict at `path` (the root of the subtree)
      paths: a flat list of all paths within that subtree (including the root path)
    """
    tasks = read_task_list()
    parent_level, index = get_parent_level(path, tasks)
    if parent_level is False or index is None:
        return []

    root = parent_level[index]

    def dfs(node, cur_path, out):
        out.append(cur_path)
        for child in node.get("sub-tasks", []):
            dfs(child, f"{cur_path}.{child['id']}", out)

    all_paths = []
    dfs(root, path, all_paths)
    return all_paths



# Remove task(s) by ID

def remove_task(task_paths: list[str], completed: bool) -> bool:
    """
    PURPOSE
      Delete one or more tasks from the task list.

    PARAMETERS
      task_paths : list[str]
        Dot-separated paths (e.g., ["0.5.9", "1.3"]) for tasks to remove.
      completed : bool
        Whether the removal counts as task completion.

    RETURNS
      bool : True if all removed successfully, False otherwise.

    SIDE EFFECTS
      - Reads and writes "task_list.json".
      - If `completed` is True and the category is "general" or "project",
        triggers automated_task_update().
    """
    completion_count = 0
    tasks = read_task_list()
    print("before task_paths: ", task_paths)
    # Add children 
    task_paths_copy = task_paths.copy()
    for path in task_paths_copy:
      task_paths += get_task_subtree(path)
    task_paths = list(set(task_paths))  # remove duplicates
    print("after task_paths: ", task_paths)
    task_paths = sorted(task_paths, key=lambda p: p.count("."), reverse=True)
    for path in task_paths:
        parent_level, index = get_parent_level(path, tasks)
        if parent_level is False:
            return False
        category = parent_level[index].get("category")
        if completed and category in ["general","project"]:
            completion_count += 1
        parent_level.pop(index)
    
        
    with open("task_list.json", "w") as f:
        json.dump(tasks, f, indent=4)
    automated_task_update(completion_count)
    return True

# change the priority of a task putting at the top or bottom with their list

def change_task_priority(path: str, increase_priority: bool) -> bool:
    """
    PURPOSE
      Move a task within its parent’s list to adjust priority.

    PARAMETERS
      path : str
        Dot-separated path (e.g., "0.5.9") to the task.
      increase_priority : bool
        True → move to top (higher priority),
        False → move to bottom (lower priority).

    RETURNS
      bool : True if priority changed, False otherwise.

    SIDE EFFECTS
      - Reads and writes "task_list.json".
    """
    tasks = json.load(open("task_list.json", "r"))
    parent_level, index = get_parent_level(path, tasks)
    if parent_level is False:
        return False
    task = parent_level.pop(index)
    if increase_priority:
        parent_level.insert(0, task)
    else:
        parent_level.append(task)
    with open("task_list.json", "w") as f:
        json.dump(tasks, f, indent=4)
    return True

# Add goal function

def add_goal(task: str, category: str):
  tasks = read_task_list()
  new_task = create_raw_task(task, category, tasks)
  tasks.append(new_task)
  with open("task_list.json", "w") as f:
      json.dump(tasks, f, indent=4)
  return new_task["id"]

# Add morning and day goal tasks

import monitor_tools

def add_goal_tasks():
    global completion_id
    if datetime.now().weekday() in [1,3,5,0]:
        add_goal("Run",category="goal")
    add_goal("Stretch",category="goal-morning")
    add_goal("Roll",category="goal-morning")
    add_goal("Brush teeth",category="goal-morning")
    add_goal("Brush hair",category="goal-morning")
    add_goal("Shave",category="goal-morning")
    add_goal("Deodorant",category="goal-morning")
    add_goal("Make bed",category="goal-morning")
    add_goal("Make tea",category="goal-morning")
    add_goal("Clean room",category="goal-morning")
    add_goal("Go to the gym",category="goal-morning")
    add_goal("Apply to at least 5 jobs",category="goal")
    completion_id = add_goal("Complete at least 10 tasks from the task list",category="goal")
    monitor_tools.run_mouse_freeze()


# Add night goal tasks

def add_night_goals():
    add_goal("Brush Teeth",category="goal-night")
    add_goal("Charge Devices",category="goal-night")
    add_goal("Put on Braces",category="goal-night")
    add_goal("Wash Dishes",category="goal-night")
    monitor_tools.run_mouse_freeze()

# Delete goal tasks

def delete_goal_tasks(postfix= None):
    filter_str = "goal"
    if postfix:
        filter_str += f"-{postfix}"

    tasks = read_task_list()
    goal_tasks = [t for t in tasks if filter_str in t["category"]]
    if goal_tasks:
        task_ids = [t["id"] for t in goal_tasks]
        cancel_task(task_ids)

# Get count of goal tasks

def get_goal_task_count():
    tasks = read_task_list()
    goal_tasks = [t for t in tasks if "goal" in t["category"]]
    return len(goal_tasks)
