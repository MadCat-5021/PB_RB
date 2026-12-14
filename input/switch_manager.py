# input/switch_manager.py
import time
import queue
import threading
import logging

from input.switch_config import (
    SWITCHES,
    MUX_COUNT,
    CHANNEL_COUNT,
    DEBOUNCE_MS,
    SCAN_INTERVAL_MS,
    MUX_SETTLE_US,
    DEFAULT_HELD_MS,
)
logger = logging.getLogger(__name__)

class SwitchManager:
    def __init__(
        self,
        event_bus,
        select_channel,
        read_mux_inputs,
    ):
        self.event_bus = event_bus
        # Hardware callbacks
        self.select_channel = select_channel
        self.read_mux_inputs = read_mux_inputs
        # Timing
        self.debounce_time = DEBOUNCE_MS / 1000
        self.scan_interval = SCAN_INTERVAL_MS / 1000
        self.settle_time = MUX_SETTLE_US / 1_000_000
        # Thread control
        self.running = False
        self.scan_thread = None
        self.event_thread = None
        # Event queue
        self.event_queue = queue.Queue()
        # Switch status
        self.states = {}
        for (mux, channel), config in SWITCHES.items():
            if not (0 <= mux < MUX_COUNT):
                raise ValueError(f"Invalid MUX: {mux}")
            if not (0 <= channel < CHANNEL_COUNT):
                raise ValueError(f"Invalid channel: {channel}")
            if "name" not in config:
                raise ValueError(
                    f"Missing switch name: MUX {mux}, "
                    f"channel {channel}"
                )
            self.states[(mux, channel)] = {
                "name": config["name"],
                # Stable switch status
                "pressed": None,
                # Raw switch status
                "raw_state": None,
                "raw_changed": 0.0,
                # HELD administration
                "pressed_at": None,
                "held_sent": False,
                # Configuration
                "held": config.get("held", 0),
                "held_ms": config.get(
                    "held_ms",
                    DEFAULT_HELD_MS
                ) / 1000,
            }

    # =====================================
    # START / STOP
    # =====================================
    def start(self):
        if self.running:
            return
        self.running = True
        self.event_thread = threading.Thread(
            target=self._event_loop,
            name="SwitchEventDispatcher",
            daemon=True,
        )
        self.scan_thread = threading.Thread(
            target=self._scan_loop,
            name="SwitchScanner",
            daemon=True,
        )
        self.event_thread.start()
        self.scan_thread.start()
        logger.info("SwitchManager started")

    def stop(self):
        if not self.running:
            return
        self.running = False
        if self.scan_thread:
            self.scan_thread.join()
        # Stop event dispatcher after pending events
        self.event_queue.put(None)
        if self.event_thread:
            self.event_thread.join()
        logger.info("SwitchManager stopped")

    # =====================================
    # SCAN LOOP
    # =====================================
    def _scan_loop(self):
        try:
            while self.running:
                scan_start = time.monotonic()
                # Read all 16 channels
                for channel in range(CHANNEL_COUNT):
                    if not self.running:
                        break
                    # Select shared S0-S3 address
                    self.select_channel(channel)
                    # Allow MUX outputs to settle
                    if self.settle_time:
                        time.sleep(self.settle_time)
                    # Read all four SIG inputs
                    #
                    # Expected result:
                    # [MUX0, MUX1, MUX2, MUX3]
                    #
                    # True  = HIGH
                    # False = LOW
                    mux_values = self.read_mux_inputs()
                    if len(mux_values) != MUX_COUNT:
                        raise ValueError(
                            "Expected four MUX input values"
                        )
                    now = time.monotonic()
                    # Process configured switches
                    for mux in range(MUX_COUNT):
                        key = (mux, channel)
                        if key not in self.states:
                            continue
                        # Active LOW
                        raw_pressed = not bool(
                            mux_values[mux]
                        )
                        self._process_switch(
                            key,
                            raw_pressed,
                            now,
                        )
                # Maintain scan interval
                elapsed = time.monotonic() - scan_start
                remaining = self.scan_interval - elapsed
                if remaining > 0:
                    time.sleep(remaining)
        except Exception:
            logger.exception("Switch scanner failed")
            self.running = False

    # =====================================
    # SWITCH PROCESSING
    # =====================================
    def _process_switch(
        self,
        key,
        raw_pressed,
        now,
    ):
        state = self.states[key]
        name = state["name"]
        # First measurement:
        # establish initial raw state
        if state["raw_state"] is None:
            state["raw_state"] = raw_pressed
            state["raw_changed"] = now
            return
        # Raw state changed
        if raw_pressed != state["raw_state"]:
            state["raw_state"] = raw_pressed
            state["raw_changed"] = now
            return
        # Debounce
        if now - state["raw_changed"] < self.debounce_time:
            return
        # First stable measurement:
        # initialize without generating an event
        if state["pressed"] is None:
            state["pressed"] = raw_pressed
            if raw_pressed:
                state["pressed_at"] = now
            return
        # Stable state changed
        if raw_pressed != state["pressed"]:
            state["pressed"] = raw_pressed
            if raw_pressed:
                # PRESSED
                state["pressed_at"] = now
                state["held_sent"] = False
                self._send_event(
                    f"PRESSED_{name}",
                    name
                )
            else:
                # RELEASED
                state["pressed_at"] = None
                state["held_sent"] = False
                self._send_event(
                    f"RELEASED_{name}",
                    name
                )
        # HELD detection
        if (
            state["pressed"]
            and state["held"]
            and not state["held_sent"]
        ):
            held_duration = (
                now - state["pressed_at"]
            )
            if held_duration >= state["held_ms"]:
                state["held_sent"] = True
                self._send_event(
                    f"HELD_{name}",
                    name
                )

    # =====================================
    # EVENT QUEUE
    # =====================================
    def _send_event(self, event_name, switch_name):
        self.event_queue.put((event_name, switch_name))

    def _event_loop(self):
        while True:
            item = self.event_queue.get()
            try:
                if item is None:
                    return
                event_name, switch_name = item
                self.event_bus.publish(
                    event_name,
                    {
                        "switch": switch_name
                    }
                )
            except Exception:
                logger.exception(
                    "Error publishing event: %s",
                    item
                )
            finally:
                self.event_queue.task_done()