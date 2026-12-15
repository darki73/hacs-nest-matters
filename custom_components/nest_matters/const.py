"""Constants for the Nest Matters integration."""
from homeassistant.const import Platform

DOMAIN = "nest_matters"
PLATFORMS = [Platform.CLIMATE, Platform.SENSOR]

# Configuration keys
CONF_MATTER_ENTITY = "matter_entity"
CONF_GOOGLE_ENTITY = "google_entity"

# Options
CONF_HVAC_MODE_SOURCE = "hvac_mode_source"
SOURCE_MATTER = "matter"
SOURCE_GOOGLE = "google"
# Matter is local (no cloud round trip or rate limit) and Nest exposes the
# same hvac modes over Matter as over the Google SDM API.
DEFAULT_HVAC_MODE_SOURCE = SOURCE_MATTER
