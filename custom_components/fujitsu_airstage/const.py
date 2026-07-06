"""Constants for the Airstage Fujitsu integration."""

DOMAIN = "fujitsu_airstage"
AIRSTAGE_LOCAL_RETRY = 5
AIRSTAGE_LOCAL_TIMEOUT_SECONDS = 20
AIRSTAGE_RETRY = 10
AIRSTAGE_SYNC_INTERVAL = 120
AIRSTAGE_SYNC_LOCAL_INTERVAL = 10

# Seconds an optimistic value is shown before reverting to the device state if
# the write has not been confirmed by a coordinator refresh.
AIRSTAGE_OPTIMISTIC_TIMEOUT = 10


VERTICAL_SWING = "Vertical Swing"


FAN_QUIET = "Quiet"


MINIMUM_HEAT = "Minimum Heat"


CONF_LOCAL = "local"
CONF_CLOUD = "cloud"
CONF_SELECT_POLLING = "select_polling"
CONF_SELECT_POLLING_DESCRIPTION = "select_polling_desc"
CONF_TURN_ON_BEFORE_SET_TEMP = "conf_turn_on_before_set_temp"
CONF_USE_HTTPS = "conf_use_https"
CONF_OPTIMISTIC = "conf_optimistic"
