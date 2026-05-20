import task_tools

def delete_goal_tasks(postfix= None):
    filter_str = "goal"
    if postfix:
        filter_str += f"-{postfix}"

    tasks = task_tools.read_task_list()
    # print(tasks)
    for task in tasks:
        if task["category"] == None:
            print(task)
    goal_tasks = [t for t in tasks if filter_str in t["category"]]
    if goal_tasks:
        task_ids = [t["id"] for t in goal_tasks]
        task_tools.cancel_task(task_ids)


delete_goal_tasks()