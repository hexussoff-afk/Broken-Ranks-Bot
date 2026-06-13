import random
import time
from typing import Optional

try:
    import pyautogui
except Exception:
    pyautogui = None


def random_offset(value: int, delta: int = 5) -> int:
    return value + random.randint(-delta, delta)


class NavigationModule:
    def __init__(self, memory_reader=None):
        self.memory_reader = memory_reader

    def move_to(self, destination: str, path: Optional[list] = None):
        print(f"NavigationModule: moving to {destination}")
        if path:
            for step in path:
                x, y = step.get("x"), step.get("y")
                self.click_at(x, y)
                time.sleep(random.uniform(0.5, 1.2))
        else:
            self.click_at(640, 360)
            time.sleep(random.uniform(1.0, 1.8))

    def click_at(self, x: int, y: int):
        x = random_offset(x, 8)
        y = random_offset(y, 8)
        print(f"NavigationModule: clicking at ({x}, {y})")
        if pyautogui is not None:
            pyautogui.moveTo(x, y, duration=random.uniform(0.2, 0.4))
            pyautogui.click()
        else:
            print("pyautogui not installed; skipping actual click.")
