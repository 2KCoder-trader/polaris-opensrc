import sys

import pyautogui
import time
import subprocess
import os


def take_desktop_screenshot():
    time.sleep(10) 
    # Take screenshot
    screenshot = pyautogui.screenshot()

    # Save to file
    screenshot.save("desktop_screenshot.png")


def put_computer_to_sleep():
    pyautogui.hotkey("fn","alt","f4")


def message_phone(message):
    from dotenv import load_dotenv
    load_dotenv()
    phone_number = os.getenv("GOOGLE_VOICE_PHONE_NUMBER", "")
    url = f"https://voice.google.com/u/0/messages?itemId=t.%2B{phone_number}"

    subprocess.Popen([
        "C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--new-window",
        url
    ])
    time.sleep(7)

    # Step 3: Type message
    # message = "Hi it's 10pm, please start your nightly routine which consists of brushing your teeth, putting on your braces, washing the dishes, charging your devices. Good night!"
    # print(f"Messaging phone with message: {message}")
    # message = "hi how are you doing today? "
    pyautogui.typewrite(message, interval=0.05)

    # Step 4: Press Enter to send
    pyautogui.press("enter")

    time.sleep(2)
    # os.system('taskkill /im chrome.exe /f')
    put_computer_to_sleep()

import json
def get_routine_goal_count():
    tasks = json.load(open("task_list.json", "r"))
    goal_tasks = [t for t in tasks if t["category"] in ["goal-morning","goal-night"]]
    return len(goal_tasks)


def run_mouse_freeze():
    x, y = pyautogui.position()  # remember current cursor position
    t0 = time.time()

    while True:
        pyautogui.moveTo(x, y, duration=0.01)  # snap cursor back
        goal_count = get_routine_goal_count()
        if goal_count == 0:
            break
        time.sleep(.5)

if __name__ == "__main__":
    if sys.argv[1] == "screenshot":
        take_desktop_screenshot()
    elif sys.argv[1] == "exit":
        put_computer_to_sleep()
    elif sys.argv[1] == "message":
        message = " ".join(sys.argv[2:])
        message_phone(message)
    elif sys.argv[1] == "freeze":
        run_mouse_freeze()

    

