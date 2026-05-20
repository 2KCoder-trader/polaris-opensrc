


import os
def put_computer_to_sleep():
    try:
        result = subprocess.run([
            "cmd.exe", "/c",
            r".screenshot\Scripts\python.exe",
            r"window_functions.py",
            "exit"
        ], capture_output=True, text=True, timeout=30)
        
        print(f"Exit code: {result.returncode}")
        if result.stdout:
            print(f"STDOUT: {result.stdout}")
        if result.stderr:
            print(f"STDERR: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        print("Command timed out after 30 seconds")
    except Exception as e:
        print(f"Error in put_computer_to_sleep: {e}")






import subprocess

# TODO screenshot venv must be in discord directory

def get__desktop_screenshot():
    subprocess.Popen([
    "cmd.exe","/c",
    r".screenshot\Scripts\python.exe",
    r"window_functions.py",
    "screenshot"
    ])



from google_tools import send_email, get_unread_screenshot_png_from_user
import time
import os
from dotenv import load_dotenv

load_dotenv()

PHONE_EMAIL = os.getenv("PHONE_EMAIL", "")


def put_phone_to_sleep():
    for i in range(5):
        send_email("lock","------------------------",to=PHONE_EMAIL)


def message_phone(message):
    subprocess.run([
    "cmd.exe","/c",
    r".screenshot\Scripts\python.exe",
    r"window_functions.py",
    "message",
    message
    ],stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )


def get_phone_screenshot():
    for i in range(5):
        send_email("scre","------------------------",to=PHONE_EMAIL)
    # message_phone("get phone screenshot")
    time.sleep(60)  # wait for email to be sent and received
    get_unread_screenshot_png_from_user()

import task_tools


mouse_is_frozen = False

def run_mouse_freeze():
    global mouse_is_frozen
    mouse_is_frozen = True
    subprocess.run([
        "cmd.exe","/c",
        r".screenshot\Scripts\python.exe",
        r"window_functions.py",
        "freeze"
        ],stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
    mouse_is_frozen = False

def get_mouse_freeze_status():
    return mouse_is_frozen


# run_mouse_freeze()

# import datetime
# print(datetime.datetime.now())
# get_phone_screenshot()
# put_phone_to_sleep()
# get__desktop_screenshot()
# put_phone_to_sleep()
# put_computer_to_sleep()

# if __name__ == "__main__":
#     trigger_shortcut()

