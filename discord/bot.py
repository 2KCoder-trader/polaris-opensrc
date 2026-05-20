import discord
from dotenv import load_dotenv
import os
from datetime import datetime
from agent import GoogleAgent
from datetime import datetime
import time
import asyncio
from instructions import get_lock_in_instructions, get_task_master_instructions
# from task_master import send_message_to_task_master
import webhook
import task_tools
import requests
import json
import schedule
import threading
import monitor_tools
import sys
import os
from typing import Optional
import google_tools
from google.genai.types import (
    Content,
    Part,
)
from timer import CancellableTimer
import subprocess
load_dotenv()

print("Finished loading imports")


instructions_status = "pending"
denied_reason = ""

intents = discord.Intents.default()
intents.message_content = True  # must also be toggled ON in the Dev Portal
client = discord.Client(intents=intents)
live_request_queue = None
CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID", "0"))


async def modify_instructions(new_instructions: str):
    """
    PURPOSE
      Overwrite the instruction file for the specified agent with the provided text.

    INPUTS
      new_instructions (str): Full instruction content to write (replaces any existing content).

    BEHAVIOR
      - Opens (or creates) "instructions.txt" for writing.
      - Writes `new_instructions` to the file, truncating any previous contents.
      - Returns a short human-readable confirmation string.

    RETURNS
      str: "Instructions are updated."

    SIDE EFFECTS
      - Creates or overwrites a file on disk: "{agent_name}_instructions.txt".

    NOTES
      - This is an async function for API consistency; it performs synchronous file I/O.
      - No validation, approval flow, or formatting checks are performed here.

    ERROR NOTES
      - May raise OSError/IOError if the file cannot be created or written (permissions, disk issues).
    """
    with open(f"task_master_agent_instructions.txt", "w") as f:
        f.write(new_instructions)
    task_master_agent.construct_agent()
    return f"Instructions for {agent_name} updated."
        
    
 
async def _send_message(channel_id, content: str):
    channel = client.get_channel(channel_id) or await client.fetch_channel(channel_id)
    await channel.send(content)



def wake_up_prompt():
    query = f"""
    1. Retrieve the user’s calendar events:
        - Include all events happening today.
        - Include tomorrow’s events, but only if they are not daily or weekly recurring.
    2. Read the task list

    3. Summarize all the emails in detail. Do not skip or omit information.
    4. Return with:
     - the morning routine list from the Morning Routine event in the calendar.
     - Events happening today
     - Event that are occuring tomorrow that are not daily or weekly recurring.
     - The current task list
     """
    response = asyncio.run(task_master_agent.call_agent(query, isolated=True))
    try:
        if response:
            google_tools.send_email(response)
    except Exception as e:
        print("Failed to send email:", e)

def check_in_prompt():
    query = f"""
    1. Retrieve the user’s calendar events:
        - Include all events happening today.
        - Include tomorrow’s events, but only if they are not daily or weekly recurring.

    2. Retrieve the current time if the current time is within the an event from the calendar then user is busy else user is free.
        - If the user is busy, do not proceed and do not respond with anything.
        - If the user is free, continue.

    3. Read the task list.

    New Unread Emails:
    {google_tools.list_primary_unread_messages()}

    4. From the emails:
        - Identify any that are related to job applications or that clearly require a response.
        - Create tasks based on these emails.
        - If an email contains a date/time (e.g., interviews, deadlines, meetings), create or suggest a calendar event.

    5. Summarize all the emails in detail. Do not skip or omit information.

    6. Return the updated task list.

    7. Respond with:
        - New tasks added
        - Calendar events created
        - Potential events suggested from email content
        - Events coming up today
        - The current task list 
    """
    response = asyncio.run(task_master_agent.call_agent(query, isolated=True))
    try:
        if response:
            google_tools.send_email(response)
    except Exception as e:
        print("Failed to send email:", e)

def go_to_sleep_prompt():
    query = f"""
    1. Retrieve the user’s calendar events that are happening tomorrow:
        - Include all events happening tommorrow.
    6. Return with:
     - the night routine list from the Night Routine event in the calendar.
     - Events happening tomorrow
     """
    response = asyncio.run(task_master_agent.call_agent(query, isolated=True))
    try:
        if response:
            google_tools.send_email(response)
    except Exception as e:
        print("Failed to send email:", e)

def get_current_time():
    now = datetime.now()
    return {
        "raw_datetime": str(now),             # e.g. "2025-08-31 14:15:42.123456"
        "time_12h": now.strftime("%I:%M %p"), # e.g. "02:15 PM"
        "weekday_name": now.strftime("%A")    # e.g. "Sunday"
    }
def get_day_of_week(date_str: str):
    """
    PURPOSE
      Convert a date string in "YYYY-MM-DD" format into the corresponding day of the week.

    INPUTS
      date_str (str): A date string formatted as "%Y-%m-%d"
                      (e.g., "2025-09-05").

    BEHAVIOR
      - Parses the input string into a datetime.date object.
      - Determines the weekday name for that date.
      - Returns it as a string (e.g., "Monday", "Tuesday").

    RETURNS
      str: Full weekday name corresponding to the given date.

    ERROR NOTES
      - Raises ValueError if the input string does not match the "%Y-%m-%d" format
        or represents an invalid date (e.g., "2025-02-30").
    """
    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    return date_obj.strftime("%A")


isDistracted = False
timer_duration = 30

def setDistracted(value: bool, device: Optional[str] = None) -> str:
    """Used only when requested by the user"""
    global isDistracted, timer_duration
    device = device or "unspecified device"
    print(f"Setting distracted mode to {value} on {device}")
    isDistracted = value
    device = device.lower()
    goal_count = task_tools.get_goal_task_count()
    if goal_count == 0:
        print("If statement 1 triggered")
        timer_duration = -1
    elif (goal_count > 0) and (not value):
        print("If statement 2 triggered")
        timer_duration = 30
    else:
        print("If statement 3 triggered")
         
        if device == "desktop":
            print("Putting computer to sleep")
            monitor_tools.put_computer_to_sleep()
        elif device == "phone":
            print("Putting phone to sleep")
            monitor_tools.put_phone_to_sleep()
        else:
            print("Putting devices to sleep")
            monitor_tools.put_phone_to_sleep()
            monitor_tools.put_computer_to_sleep()
        timer_duration = 5

    
    return f"Distracted mode set to {value} on {device}"

print("Creating task master agent")


task_master_agent = GoogleAgent(
    name="task_master_agent",
    tools=[
        task_tools.read_task_list,
        task_tools.change_task_priority, 
        task_tools.modify_task, 
        task_tools.add_task, 
        task_tools.remove_task, 
        modify_instructions,
        get_day_of_week,
        google_tools.get_events_on_date, 
        google_tools.create_single_event, 
        google_tools.delete_event,
        get_current_time,
        google_tools.list_primary_unread_messages,
        setDistracted,
        google_tools.refresh_tokens
        ],
    channel_url=os.getenv("LOCK_IN_WEBHOOK_URL"))




# Github commit code

print("Committing to github")

def sync_to_github():
    def sh(cmd, allow_fail=False):
        r = subprocess.run(cmd, text=True, capture_output=True)
        if r.returncode != 0 and not allow_fail:
            raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
        return r.stdout.strip()

    sh(["git", "add", "../discord/*.py"])
    out = bool(sh(["git", "diff", "--staged", "--name-only"]).strip())
    if not out:
        print("No changes to commit")
        return None
    name_status = sh(["git", "diff", "--staged", "--name-status"])
    patch = sh(["git", "diff", "--staged", "--patch", "--unified=0"])
    response = asyncio.run(task_master_agent.github_commit_response(name_status,patch))
    response = response.strip().removeprefix("```json").removesuffix("```").strip()
    response_json = json.loads(response)
    sh(["git", "commit", "-m", response_json["commit"], "-m", response_json["description"]])
    sh(["git", "push", "origin", "main"])
threading.Thread(target=sync_to_github).start()







# Schedulare stuff


morning_prompt = "Hi, what time is it? Can u please tell me what my morning routine is you can find it in my calendar"
night_prompt = "Hi, what time is it? Can u please tell me what my night routine is you can find it in my calendar, and what events I have tomorrow"






def morning_call():
    print("Morning Call")
    task_tools.add_goal_tasks()
    asyncio.run(task_master_agent.call_agent(morning_prompt, isolated=False))

def night_call():
    print("Night Call")
    task_tools.delete_goal_tasks("morning")
    task_tools.add_night_goals()
    message = "Hi it's 10pm, please start your nightly routine which consists of brushing your teeth, putting on your braces, washing the dishes, charging your devices. Good night!"
    monitor_tools.message_phone(message)
    asyncio.run(task_master_agent.call_agent(night_prompt, isolated=False))


def monitor():
    global timer_duration
    while timer_duration > 0:
        print("Starting monitor cycle with timer duration:", timer_duration, "@ ", datetime.now())
        if not google_tools.is_user_busy():
            asyncio.run(task_master_agent.monitor_call())
        if timer_duration <= 0:
            break
        time.sleep(60*timer_duration)

schedule_error = ""
stop_event = threading.Event()
def get_routine_goal_count():
    tasks = json.load(open("task_list.json", "r"))
    goal_tasks = [t for t in tasks if t["category"] in ["goal-morning","goal-night"]]
    return len(goal_tasks)
def monitor_routine():
    while True:
        goal_count = get_routine_goal_count()
        if goal_count == 0:
            break
        if monitor_tools.get_mouse_freeze_status() == False:
            monitor_tools.run_mouse_freeze()
        time.sleep(300)

from PIL import Image, ImageChops
import numpy as np

def monitor_sleep():
    while True:
        time.sleep(60)
        monitor_tools.get__desktop_screenshot()
        img1 = Image.open("desktop_screenshot.jpg").convert("RGB")
        time.sleep(300)
        monitor_tools.get__desktop_screenshot()
        img2 = Image.open("desktop_screenshot.jpg").convert("RGB")
        diff = ImageChops.difference(img1, img2)
        diff_np = np.array(diff)
        score = np.mean(diff_np)
        if score > 15:
            monitor_tools.put_computer_to_sleep()
        if datetime.now().hour >= 6:
            break
        time.sleep(60)


def run_scheduler():
    try:
        schedule.every().day.at("22:00").do(night_call)
        schedule.every().day.at("00:00").do(monitor_sleep)
        schedule.every().day.at("07:30").do(morning_call)
        schedule.every().day.at("07:31").do(monitor_routine)
        schedule.every().day.at("08:00").do(monitor)
        schedule.every().day.at("01:00").do(task_tools.delete_goal_tasks)
        while True:
            schedule.run_pending()
            if stop_event.is_set():
                break
            time.sleep(1)
            # jobs = schedule.get_jobs()
            # for job in jobs:
            #     print(f"Scheduled job: {job}")
    except Exception as e:
        global schedule_error
        schedule_error = str(e)
        print("Scheduler error:", e)

threading.Thread(target=run_scheduler).start()


update = True

@client.event
async def on_ready():
    global live_request_queue
    goal_count = task_tools.get_goal_task_count()
    if goal_count == 0:
        task_tools.add_goal_tasks()
    
    # TODO remove this
    # add_goal_tasks()
    threading.Thread(target=monitor).start()
    # morning_call()
    # delete_goal_tasks()

    await task_master_agent.call_agent("Session started. You are now online.")
    

def toggle_update_on():
    global update
    update = True
    timer.cancel()

timer = CancellableTimer(toggle_update_on)



dev_mode = False

async def run_prompt(message: discord.Message):
    global update
    prompt = ""
    if update:
        prompt += "Tell me what events in my calendar I have coming up for today and show my task list and "
    prompt += message.content
    async with message.channel.typing():
        await task_master_agent.call_agent(prompt)
    if update:
        update = False
        timer.start(60)

task_list_channel_id = int(os.getenv("TASK_LIST_CHANNEL_ID", "0"))
user_id = int(os.getenv("DISCORD_USER_ID", "0"))
control_center_channel_id = int(os.getenv("CONTROL_CENTER_CHANNEL_ID", "0"))
dev_channel_id = int(os.getenv("DEV_CHANNEL_ID", "0"))

@client.event
async def on_message(message: discord.Message):
    global instructions_status
    print(message)
   


    # This allows two bots to be running where you would communicate to one through dev channel and the other through the task list channel
    if message.author.id == user_id and message.channel.id == task_list_channel_id and not dev_mode:
        await run_prompt(message)
    elif message.author.id == user_id and message.channel.id == dev_channel_id and dev_mode:
        await run_prompt(message)
        
        
    # elif message.author.id == task_master_agent_id and message.channel.id == task_list_channel_id:
    elif message.author.id == user_id and message.channel.id == control_center_channel_id:
        if message.content == "kill":
            stop_event.set()
            await client.close()
        if message.content == "error":
            await message.channel.send(f"Scheduler error: {schedule_error}")
        if message.content.startswith("add"):
            task_tools.add_task_wrapper(message.content[4:])
        
            


if __name__ == "__main__":
    token = os.getenv("DISCORD_BOT_TOKEN_LOCK_IN")
    if not token:
        raise SystemExit("Set DISCORD_BOT_TOKEN.")
    client.run(token)