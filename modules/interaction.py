import random
import time
from pathlib import Path
from typing import Optional, Union

try:
    import pyautogui
except Exception:
    pyautogui = None


def random_offset(value: int, delta: int = 4) -> int:
    return value + random.randint(-delta, delta)


class InteractionModule:
    def __init__(self, memory_reader=None, templates_dir: str = "templates", config: dict = None):
        self.memory_reader = memory_reader
        self.templates_dir = Path(templates_dir)
        self.config = config or {}
        self.assets_dir = Path(self.config.get("assets_dir", "")) if self.config.get("assets_dir") else None

    def log(self, message: str):
        print(f"InteractionModule: {message}")

    def _resolve_template_path(self, template_name: str) -> Path:
        candidate = Path(template_name)
        if candidate.is_absolute():
            return candidate

        primary = self.templates_dir / template_name
        if primary.exists():
            return primary

        if self.assets_dir:
            secondary = self.assets_dir / template_name
            if secondary.exists():
                return secondary

        return primary

    def click_at(self, x: int, y: int):
        x = random_offset(x, 6)
        y = random_offset(y, 6)
        print(f"InteractionModule: clicking at ({x}, {y})")
        if pyautogui is not None:
            pyautogui.moveTo(x, y, duration=random.uniform(0.2, 0.5))
            pyautogui.click()
        else:
            print("pyautogui not available; skipping click.")

    def click_by_coord(self, coord_descriptor: Union[str, dict]) -> bool:
        if isinstance(coord_descriptor, dict):
            x = int(coord_descriptor.get("x", 640))
            y = int(coord_descriptor.get("y", 360))
            self.click_at(x, y)
            return True

        coords = self.config.get(coord_descriptor)
        if not coords or not isinstance(coords, dict):
            print(f"Coordinate fallback not found: {coord_descriptor}")
            return False

        x = int(coords.get("x", 640))
        y = int(coords.get("y", 360))
        self.click_at(x, y)
        return True

    def find_and_click(self, template_name: str, threshold: float = 0.8) -> bool:
        template_path = self._resolve_template_path(template_name)
        if self.memory_reader is None:
            return False

        image = self.memory_reader.capture_game_window()
        if image is not None and template_path.exists():
            matches = self.memory_reader.find_template(image, template_path, threshold=threshold)
            if matches:
                x, y, score = matches[0]
                self.log(f"Found {template_name} at ({x}, {y}) score={score:.2f}")
                self.click_at(x, y)
                return True
            self.log(f"Template not found on screen: {template_name}")
        else:
            if image is None:
                self.log("No screen capture available, attempting coordinate fallback.")
            else:
                self.log(f"Template file not found: {template_path}, attempting coordinate fallback.")

        fallback_name = template_name.replace(".png", "_coords")
        return self.click_by_coord(fallback_name)

    def press_key(self, key: str):
        print(f"InteractionModule: pressing key {key}")
        if pyautogui is not None:
            pyautogui.press(key)
        else:
            print("pyautogui not available; skipping key press.")

    def should_rest(self) -> bool:
        if self.memory_reader is None:
            return False
        state = self.memory_reader.get_current_state_from_screen()
        if state.get("needs_rest"):
            self.log(f"Rest needed: HP={state.get('hp_pct')}%, MP={state.get('mana_pct')}%, Stamina={state.get('stamina_pct')}%")
            return True
        return False

    def rest_until_full(self, timeout: float = 180.0) -> bool:
        rest_key = self.config.get("rest_key", "r")
        poll_interval = float(self.config.get("rest_poll_interval", 1.5))
        self.log(f"Resting with key '{rest_key}' until status bars recover or timeout {timeout}s")
        self.press_key(rest_key)
        start = time.time()
        while time.time() - start < timeout:
            state = self.memory_reader.get_current_state_from_screen()
            if not state.get("needs_rest"):
                self.log("Rest complete; status bars recovered.")
                return True
            time.sleep(poll_interval)
        self.log("Rest timeout reached before full recovery.")
        return False

    def perform_combat(self, grot_id: str) -> bool:
        print(f"InteractionModule: performing combat for {grot_id}")

        if self.memory_reader is None:
            time.sleep(random.uniform(2.0, 4.0))
            return True

        start = time.time()
        timeout = self.config.get("combat_timeout_seconds", 45)

        while time.time() - start < timeout:
            state = self.memory_reader.get_current_state_from_screen()
            if state.get("player_dead"):
                print("InteractionModule: player death detected")
                return False
            if state.get("needs_rest"):
                self.log("Low status detected during combat, attempting to rest.")
                if self.rest_until_full(self.config.get("rest_timeout_seconds", 120)):
                    self.log("Rest recovered status during combat loop.")
                    continue
                self.log("Rest failed during combat; aborting.")
                return False
            if not state.get("in_combat"):
                print("InteractionModule: combat appears finished")
                return True

            print("InteractionModule: in combat, clicking center to keep fight moving")
            self.click_at(self.config.get("screen", {}).get("width", 1280) // 2,
                          self.config.get("screen", {}).get("height", 720) // 2)
            time.sleep(random.uniform(1.0, 1.6))

        print("InteractionModule: combat timeout exceeded")
        return False

    def template_exists(self, template_name: str, threshold: float = 0.8) -> bool:
        if self.memory_reader is None:
            return False
        image = self.memory_reader.capture_game_window()
        if image is None:
            return False
        template_path = self._resolve_template_path(template_name)
        if not template_path.exists():
            return False
        return len(self.memory_reader.find_template(image, template_path, threshold=threshold)) > 0

    def find_template_center(self, template_name: str, threshold: float = 0.8) -> Optional[tuple]:
        if self.memory_reader is None:
            return None
        image = self.memory_reader.capture_game_window()
        if image is None:
            return None
        template_path = self.templates_dir / template_name
        if not template_path.exists():
            return None
        matches = self.memory_reader.find_template(image, template_path, threshold=threshold)
        if not matches:
            return None
        return matches[0]
