# input/switch_config.py

MUX_COUNT = 4
CHANNEL_COUNT = 16
DEBOUNCE_MS = 30
SCAN_INTERVAL_MS = 1
MUX_SETTLE_US = 100
DEFAULT_HELD_MS = 1000

# Switch mapping
# Key: (MUX, CHANNEL)
# held:
#   0 = No HELD event
#   1 = HELD event enabled
# held_ms:
#   Optional individual HELD time in milliseconds

SWITCHES = {
    # =================================
    # MULTIPLEXER 0
    # =================================
    (0, 0): {
        "name": "LEFT_FLIPPER",
        "held": 1,
        "held_ms": 2000,
    },
    (0, 1): {
        "name": "RIGHT_FLIPPER",
        "held": 1,
        "held_ms": 2000,
    },
    (0, 2): {
        "name": "START_BUTTON",
        "held": 1,
        "held_ms": 5000,
    },
    (0, 3): {
        "name": "LEFT_SLINGSHOT",
    },
    # =================================
    # MULTIPLEXER 1
    # =================================
    (1, 0): {
        "name": "SLINGSHOT_LEFT",
    },
    (1, 1): {
        "name": "SLINGSHOT_RIGHT",
    },
    # =================================
    # MULTIPLEXER 2
    # =================================
    (2, 0): {
        "name": "TARGET_01",
    },
    # =================================
    # MULTIPLEXER 3
    # =================================
    (3, 0): {
        "name": "COIN_SWITCH",
    },
}
