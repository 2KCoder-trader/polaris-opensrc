import threading
import time


class CancellableTimer:
    def __init__(self, callback=None):
        self.duration = 0
        self.callback = callback
        self._cancelled = threading.Event()
        self._thread = None
        self.status = "inactive"
        self.time_left = 0

    def start(self, duration_minutes):
        if (duration_minutes <= 0):
            self.status = "sleeping"
            return "Timer is now in sleep mode."
        self.duration = duration_minutes * 60
        # self.callback = callback
        self.cancel()
        self.status = "active"
        self._cancelled.clear()
        self._thread = threading.Thread(target=self._run)
        self._thread.start()
        return "Timer started for {duration_minutes} minutes."

    def cancel(self):
        self._cancelled.set()
        print("❌ Timer cancelled.")

    def _run(self):
        print(f"Running timer...{self.duration} and {self._cancelled.is_set()}")
        while not self._cancelled.is_set():
            end_time = time.time() + self.duration
            while not self._cancelled.is_set() and time.time() < end_time:
                remaining = int(end_time - time.time())
                self.time_left = remaining
                mins, secs = divmod(remaining, 60)
                print(f"\rTime left: {mins:02d}:{secs:02d}", end="", flush=True)
                time.sleep(1)
            self.status = "inactive"
            self.time_left = 0
            if self.callback and not self._cancelled.is_set():
                print("hello r u triggering")
                self.callback()
    def get_status(self):
        return [self.status, self.time_left]
# if __name__ == "__main__":
#     timer = CancellableTimer()  # 6 seconds
#     # def agent_action():
#     #     print("🤖 Agent triggered!")
#     #     print(timer.get_status())

    
#     timer.start(10)
#     timer.cancel()
#     time.sleep(1)
#     timer.start(0.1)

    # Example: cancel after 3 seconds
    # time.sleep(3)
    # timer.cancel()
    