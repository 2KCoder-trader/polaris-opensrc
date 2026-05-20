import pyautogui
import time

def fake_freeze(duration=5):
    print("Simulating freeze for", duration, "seconds.")
    x, y = pyautogui.position()  # remember current cursor position
    t0 = time.time()

    while time.time() - t0 < duration:
        pyautogui.moveTo(x, y, duration=0.01)  # snap cursor back
        time.sleep(0.01)

    print("Unfrozen.")

if __name__ == "__main__":
    fake_freeze(5)