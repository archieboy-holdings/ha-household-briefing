"""Constants for the Household Briefing integration."""

DOMAIN = "household_briefing"

SIGNAL_BRIEFING_UPDATED = f"{DOMAIN}_updated"
EVENT_BRIEFING_GENERATED = f"{DOMAIN}_generated"

SERVICE_GENERATE = "generate"

CONF_BATTERY_THRESHOLD = "battery_threshold"
CONF_INCLUDE_WEATHER = "include_weather"
CONF_INCLUDE_CALENDAR = "include_calendar"
CONF_INCLUDE_PEOPLE = "include_people"
CONF_INCLUDE_HOUSE = "include_house"
CONF_INCLUDE_ATTENTION = "include_attention"
CONF_NOTIFY = "create_notification"

DEFAULT_BATTERY_THRESHOLD = 20
DEFAULT_OPTIONS = {
    CONF_BATTERY_THRESHOLD: DEFAULT_BATTERY_THRESHOLD,
    CONF_INCLUDE_WEATHER: True,
    CONF_INCLUDE_CALENDAR: True,
    CONF_INCLUDE_PEOPLE: True,
    CONF_INCLUDE_HOUSE: True,
    CONF_INCLUDE_ATTENTION: True,
    CONF_NOTIFY: False,
}

ATTR_BRIEFING = "briefing"
ATTR_GENERATED_AT = "generated_at"
ATTR_WORD_COUNT = "word_count"
