import time
from typing import Dict


class GrottoHandlersModule:
    def __init__(self, navigation=None, interaction=None, memory_reader=None, config: Dict = None):
        self.navigation = navigation
        self.interaction = interaction
        self.memory_reader = memory_reader
        self.config = config or {}

    def enter_grotto(self, grot_id: str) -> bool:
        cfg = self.config.get(grot_id, {})
        entrance_template = cfg.get("entrance_template")
        entrance_coords = cfg.get("entrance_coords")
        entered = False

        if entrance_template and self.interaction.find_and_click(entrance_template):
            entered = True
        elif entrance_coords:
            entered = self.interaction.click_by_coord(entrance_coords)

        if not entered:
            return False

        extra_clicks = cfg.get("entry_clicks", [])
        for click in extra_clicks:
            time.sleep(0.3)
            if isinstance(click, dict):
                self.interaction.click_by_coord(click)
            else:
                self.interaction.find_and_click(click)

        return True

    def handle_combat(self, grot_id: str) -> bool:
        print(f"GrottoHandlersModule: handling combat for {grot_id}")
        if self.interaction is None:
            return False
        return self.interaction.perform_combat(grot_id)

    def collect_object(self, grot_id: str) -> bool:
        print(f"GrottoHandlersModule: collecting object for {grot_id}")
        cfg = self.config.get(grot_id, {})
        candidates = list(cfg.get("object_templates", []))
        success_template = cfg.get("success_template")
        randomize = cfg.get("randomize_object_templates", False)

        if randomize:
            import random
            random.shuffle(candidates)

        for template_name in candidates:
            self.interaction.log(f"Trying object template {template_name} for {grot_id}")
            if self.interaction.find_and_click(template_name):
                time.sleep(0.8)
                if success_template:
                    if self.interaction.template_exists(success_template):
                        self.interaction.log(f"Found success template after clicking {template_name}")
                        return True
                    self.interaction.log(f"Template {template_name} was not successful, continuing search")
                    continue
                return True

        object_coords = cfg.get("object_coords")
        if object_coords:
            return self.interaction.click_by_coord(object_coords)

        return False

    def exit_grotto(self) -> None:
        print("GrottoHandlersModule: exiting grotto")
        if self.interaction is not None:
            self.interaction.click_at(50, 50)
