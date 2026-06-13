import time
from pathlib import Path
from typing import List, Tuple, Dict, Optional

try:
    import mss
    import numpy as np
    import cv2
except Exception:
    mss = None
    np = None
    cv2 = None


class MemoryReaderModule:
    """CV-based memory reader replacement.

    Functions:
    - capture_game_window()
    - find_template()
    - detect_sarcophagi()
    - update_cooldowns()/load/save
    - get_current_state_from_screen()
    - get_player_status()
    """

    def __init__(self, templates_dir: str = "templates", config: dict = None, cooldown_store: str = "cooldowns.json"):
        self.templates_dir = Path(templates_dir)
        self.config = config or {}
        self.cooldown_store = Path(cooldown_store)
        self.last_breath_time: Dict[str, float] = {}
        self._load_cooldowns()

    def _load_cooldowns(self):
        if not self.cooldown_store.exists():
            return
        try:
            import json

            with self.cooldown_store.open("r", encoding="utf-8") as f:
                data = json.load(f)
            self.last_breath_time = {k: float(v) for k, v in data.get("last_breath_time", {}).items()}
        except Exception:
            self.last_breath_time = {}

    def _save_cooldowns(self):
        try:
            import json

            data = {"last_breath_time": self.last_breath_time}
            with self.cooldown_store.open("w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def capture_game_window(self) -> Optional[np.ndarray]:
        """Capture the full screen (or game window). Returns BGR image or None if dependencies missing."""
        if mss is None:
            print("capture_game_window: mss/opencv not available")
            return None
        with mss.mss() as sct:
            monitor = sct.monitors[0]
            img = sct.grab(monitor)
            arr = np.array(img)
            # mss returns BGRA
            if arr.shape[2] == 4:
                arr = arr[:, :, :3]
            return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)

    def find_template(self, haystack: np.ndarray, template_path: Path, threshold: float = 0.8) -> List[Tuple[int, int, float]]:
        """Find occurrences of template in haystack. Returns list of (x,y,score) top-left coordinates."""
        results: List[Tuple[int, int, float]] = []
        if cv2 is None or np is None:
            return results
        if not template_path.exists():
            return results
        tpl = cv2.imread(str(template_path))
        if tpl is None:
            return results
        res = cv2.matchTemplate(haystack, tpl, cv2.TM_CCOEFF_NORMED)
        loc = np.where(res >= threshold)
        w, h = tpl.shape[1], tpl.shape[0]
        for pt in zip(*loc[::-1]):
            score = float(res[pt[1], pt[0]])
            results.append((int(pt[0] + w / 2), int(pt[1] + h / 2), score))
        return results

    def detect_sarcophagi(self, image: np.ndarray, pattern_name: str = "sarcophagus") -> List[Dict]:
        """Scan templates folder for sarcophagus templates and return sorted matches.

        Returns list of dicts: {"name": template_name, "x": x, "y": y, "score": score}
        Sorted left-to-right, top-to-bottom by x then y.
        """
        matches: List[Dict] = []
        if image is None:
            return matches
        # search common template folders
        candidates = list(self.templates_dir.rglob(f"*{pattern_name}*.png"))
        for tpl in candidates:
            found = self.find_template(image, tpl, threshold=0.78)
            for x, y, score in found:
                matches.append({"name": tpl.name, "x": x, "y": y, "score": score, "path": str(tpl)})
        # sort by y then x (top-to-bottom, left-to-right)
        matches = sorted(matches, key=lambda m: (m["y"], m["x"]))
        return matches

    def update_cooldowns(self, grot_id: str, obtained: bool):
        """If obtained=True, set last_breath_time for grot_id to now; otherwise do nothing."""
        if obtained:
            self.last_breath_time[grot_id] = time.time()
            self._save_cooldowns()

    def grot_ready(self, grot_id: str, cooldown_seconds: int = 600) -> bool:
        """Return True if grot is ready (cooldown expired) or has no record."""
        last = self.last_breath_time.get(grot_id)
        if last is None:
            return True
        return (time.time() - last) >= cooldown_seconds

    def _read_bar_fill(self, image: np.ndarray, region: Dict, threshold: int = 130) -> Optional[int]:
        if image is None or region is None:
            return None
        x1 = int(region.get("x1", 0))
        y1 = int(region.get("y1", 0))
        x2 = int(region.get("x2", 0))
        y2 = int(region.get("y2", 0))
        if x2 <= x1 or y2 <= y1:
            return None
        crop = image[y1:y2, x1:x2]
        if crop.size == 0:
            return None
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        mask = gray >= threshold
        filled = float(mask.sum()) / float(mask.size) * 100.0
        return int(max(0, min(100, filled)))

    def get_player_status(self, image: Optional[np.ndarray] = None) -> Dict:
        if image is None:
            image = self.capture_game_window()
        status: Dict = {
            "hp_pct": None,
            "mana_pct": None,
            "stamina_pct": None,
            "needs_rest": False,
        }
        bar_config = self.config.get("status_bars", {})
        threshold = int(self.config.get("status_bar_threshold", 130))
        for key in ("hp", "mana", "stamina"):
            region = bar_config.get(key)
            status[f"{key}_pct"] = self._read_bar_fill(image, region, threshold=threshold)

        rest_threshold = int(self.config.get("rest_threshold_pct", 59))
        low_values = [status[k] for k in ("hp_pct", "mana_pct", "stamina_pct") if status[k] is not None]
        if low_values and any(value < rest_threshold for value in low_values):
            status["needs_rest"] = True
        return status

    def get_current_state_from_screen(self) -> Dict:
        """High-level detector that returns helpful flags for state machine.

        Example returned dict:
        {
          "in_combat": False,
          "hp_low": False,
          "inventory_full": False,
          "sarcophagi": [{...}],
        }
        """
        img = self.capture_game_window()
        state: Dict = {}
        state["sarcophagi"] = self.detect_sarcophagi(img) if img is not None else []
        player_status = self.get_player_status(img)
        state.update(player_status)
        # placeholder detectors — look for inventory_full.png or player_dead.png
        def _exists(template_name: str) -> bool:
            tpl = self.templates_dir / template_name
            if not tpl.exists() or img is None:
                return False
            return len(self.find_template(img, tpl, threshold=0.85)) > 0

        state["inventory_full"] = _exists("inventory_full.png")
        state["player_dead"] = _exists("player_dead.png")
        # in_combat heuristic: presence of AP UI template
        state["in_combat"] = _exists("combat_ap.png")
        # add timestamp
        state["timestamp"] = time.time()
        return state


if __name__ == "__main__":
    mr = MemoryReaderModule()
    print("Capturing screen and detecting sarcophagi (requires mss and opencv)")
    img = mr.capture_game_window()
    if img is None:
        print("Dependencies missing or capture failed. Install mss/opencv-python/numpy.")
    else:
        sarcs = mr.detect_sarcophagi(img)
        print(f"Found {len(sarcs)} sarcophagus matches:\n", sarcs)
