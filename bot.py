import logging
import random
import time
from pathlib import Path

from modules.grotto_handlers import GrottoHandlersModule
from modules.interaction import InteractionModule
from modules.memory_reader import MemoryReaderModule
from modules.navigation import NavigationModule
from utils import load_json


class StateMachine:
    STATE_IDLE = "IDLE"
    STATE_PREPARE = "PREPARE"
    STATE_ENTER_GROTTO = "ENTER_GROTTO"
    STATE_COMBAT = "COMBAT"
    STATE_COLLECT_OBJECT = "COLLECT_OBJECT"
    STATE_EXIT_GROTTO = "EXIT_GROTTO"
    STATE_ERROR_RECOVERY = "ERROR_RECOVERY"

    def __init__(self, config_path: str = "config.json"):
        self.config_path = Path(config_path)
        self.config = load_json(str(self.config_path))
        self.state = self.STATE_IDLE
        self.memory = MemoryReaderModule(self.config.get("templates_dir", "templates"), config=self.config)
        self.navigation = NavigationModule(self.memory)
        self.interaction = InteractionModule(
            self.memory,
            self.config.get("templates_dir", "templates"),
            config=self.config,
        )
        self.grotto = GrottoHandlersModule(self.navigation, self.interaction, self.memory, config=self.config)
        self._setup_logger()
        self.grotto_sequence = self.config.get(
            "grotto_sequence",
            [key for key in self.config.keys() if key.startswith("grotto_")],
        )
        self.current_grotto_index = 0
        self.current_grotto_id = None
        self.cycle_count = 0
        self.max_cycles = self.config.get("max_cycles", 1)
        self.total_gold_spent = 0

    def _setup_logger(self):
        log_file = self.config.get("log_file", "bot_log.txt")
        level_name = self.config.get("log_level", "INFO").upper()
        level = getattr(logging, level_name, logging.INFO)
        logging.basicConfig(
            filename=log_file,
            filemode="a",
            format="[%(asctime)s] [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            level=level,
        )
        self.logger = logging.getLogger("BRBot")
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", "%H:%M:%S"))
        self.logger.addHandler(console_handler)

    def log(self, message: str, level: str = "info"):
        getattr(self.logger, level.lower(), self.logger.info)(message)

    def run(self):
        if not self.grotto_sequence:
            self.log("No grotto sequence configured.", "error")
            return

        self.state = self.STATE_PREPARE
        self.log(f"Starting bot {self.config.get('bot_name', 'BrokenRanksBot')}.")

        while self.cycle_count < self.max_cycles:
            try:
                self.process_state()
            except Exception as exc:
                self.log(f"Unhandled error: {exc}", "error")
                self.state = self.STATE_ERROR_RECOVERY
            time.sleep(self.config.get("loop_delay", 0.5))

        self.log(f"Finished bot loop. Total gold spent: {self.total_gold_spent}")

    def process_state(self):
        self.log(f"State: {self.state}")
        if self.state == self.STATE_PREPARE:
            self._prepare_next_grotto()
        elif self.state == self.STATE_ENTER_GROTTO:
            self._enter_grotto()
        elif self.state == self.STATE_COMBAT:
            self._combat()
        elif self.state == self.STATE_COLLECT_OBJECT:
            self._collect_object()
        elif self.state == self.STATE_EXIT_GROTTO:
            self._exit_grotto()
        elif self.state == self.STATE_ERROR_RECOVERY:
            self._recover_error()
        else:
            self.log(f"Unknown state: {self.state}", "warning")
            self.state = self.STATE_ERROR_RECOVERY

    def _prepare_next_grotto(self):
        if self.current_grotto_index >= len(self.grotto_sequence):
            self.current_grotto_index = 0
            self.cycle_count += 1
            if self.cycle_count >= self.max_cycles:
                self.state = self.STATE_IDLE
                self.log("Completed all grotto cycles.")
                return

        self.current_grotto_id = self.grotto_sequence[self.current_grotto_index]
        self.log(f"Preparing grotto: {self.current_grotto_id}")
        if self.interaction.should_rest():
            self.log("Status below threshold before entry; resting until full.")
            self.interaction.rest_until_full()
        self.state = self.STATE_ENTER_GROTTO

    def _enter_grotto(self):
        self.log(f"Entering grotto: {self.current_grotto_id}")
        success = self.grotto.enter_grotto(self.current_grotto_id)
        if success:
            entry_cost = self.config.get("grotto_costs", {}).get(self.current_grotto_id, self.config.get("entry_cost", 40000))
            self.total_gold_spent += entry_cost
            self.log(f"Paid {entry_cost} gold to enter {self.current_grotto_id}. Total spent: {self.total_gold_spent}")
            self.human_sleep(0.8, 1.4)
            self.state = self.STATE_COMBAT
        else:
            self.log(f"Failed to enter {self.current_grotto_id}.", "error")
            self.state = self.STATE_ERROR_RECOVERY

    def _combat(self):
        self.log(f"Starting combat sequence for {self.current_grotto_id}.")
        combat_result = self.grotto.handle_combat(self.current_grotto_id)
        if combat_result:
            self.log(f"Combat finished for {self.current_grotto_id}.")
            self.state = self.STATE_COLLECT_OBJECT
        else:
            self.log(f"Combat failed or timed out in {self.current_grotto_id}.", "error")
            self.state = self.STATE_ERROR_RECOVERY

    def _collect_object(self):
        self.log(f"Collecting target object for {self.current_grotto_id}.")
        object_result = self.grotto.collect_object(self.current_grotto_id)
        if object_result:
            self.log(f"Target object collected for {self.current_grotto_id}.")
            self.state = self.STATE_EXIT_GROTTO
        else:
            self.log(f"Failed to collect target object in {self.current_grotto_id}.", "error")
            self.state = self.STATE_ERROR_RECOVERY

    def _exit_grotto(self):
        self.log(f"Exiting {self.current_grotto_id} and returning to start.")
        self.grotto.exit_grotto()
        self.current_grotto_index += 1
        self.state = self.STATE_PREPARE

    def _recover_error(self):
        self.log("Recovering from error state.", "warning")
        if self.current_grotto_id:
            self.log(f"Resetting after failure in {self.current_grotto_id}.")
        self.navigation.move_to("main_sarcophagus")
        self.current_grotto_index += 1
        self.state = self.STATE_PREPARE

    def human_sleep(self, minimum: float = 0.8, maximum: float = 1.6):
        delay = random.uniform(minimum, maximum)
        self.log(f"Human-like pause: {delay:.2f}s")
        time.sleep(delay)
