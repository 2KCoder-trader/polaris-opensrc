import subprocess
import os
import time
import pyautogui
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
pyautogui.typewrite("Hi", interval=0.05)

# Step 4: Press Enter to send
pyautogui.press("enter")

time.sleep(2)
os.system('taskkill /im chrome.exe /f')