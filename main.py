
# main.py
import logging
from gameplay.game import Game
from core.event_bus import EventBus
from input.switch_manager import SwitchManager
# Hardware GPIO callbacks
from hardware.switch_gpio import (
    select_channel,
    read_mux_inputs,
)

def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    logger = logging.getLogger(__name__)
    event_bus = EventBus()
    switch_manager = SwitchManager(
        event_bus=event_bus,
        select_channel=select_channel,
        read_mux_inputs=read_mux_inputs,
    )
    game = Game()
    try:
        logger.info("Starting PB_RB")
        # Start switch scanning
        switch_manager.start()
        # Start game
        game.run()
    except KeyboardInterrupt:
        logger.info("PB_RB interrupted")
    except Exception:
        logger.exception("Fatal error in PB_RB")
        raise
    finally:
        logger.info("Stopping PB_RB")
        switch_manager.stop()
        logger.info("PB_RB stopped")

if __name__ == "__main__":
    main()
