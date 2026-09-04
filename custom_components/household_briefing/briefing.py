"""Compose a plain-English household briefing from the current state machine.

Everything here reads local state only. No network calls, no cloud, no
external services — the text is assembled deterministically so it works on
every installation with zero configuration and nothing ever leaves the house.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATTERY_THRESHOLD,
    CONF_INCLUDE_ATTENTION,
    CONF_INCLUDE_CALENDAR,
    CONF_INCLUDE_HOUSE,
    CONF_INCLUDE_PEOPLE,
    CONF_INCLUDE_WEATHER,
    DEFAULT_OPTIONS,
)

_LOGGER = logging.getLogger(__name__)

OPEN_CLASSES = {"door", "window", "garage_door", "opening", "gate"}
SKIP_STATES = {"unknown", "unavailable"}
MAX_EVENTS = 8
MAX_NAMED_ITEMS = 6

CONDITION_WORDS = {
    "clear-night": "clear",
    "cloudy": "cloudy",
    "exceptional": "unusual weather",
    "fog": "foggy",
    "hail": "hailing",
    "lightning": "stormy",
    "lightning-rainy": "stormy with rain",
    "partlycloudy": "partly cloudy",
    "pouring": "pouring rain",
    "rainy": "rainy",
    "snowy": "snowy",
    "snowy-rainy": "a wintry mix",
    "sunny": "sunny",
    "windy": "windy",
    "windy-variant": "windy",
}


def join_names(items: list[str]) -> str:
    """['a'] -> 'a'; ['a','b'] -> 'a and b'; ['a','b','c'] -> 'a, b, and c'."""
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def _friendly(state) -> str:
    return state.attributes.get("friendly_name") or state.entity_id


def _part_of_day(hour: int) -> str:
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 21:
        return "evening"
    return "night"


def _greeting(now) -> str:
    part = _part_of_day(now.hour)
    day = now.strftime("%A, %B ") + str(now.day)
    if part == "night":
        return f"Good evening. It is {day}."
    return f"Good {part}. It is {day}."


def _round_temp(value: Any) -> str | None:
    try:
        return str(round(float(value)))
    except (TypeError, ValueError):
        return None


async def _weather_sentences(hass: HomeAssistant) -> list[str]:
    entities = sorted(hass.states.async_all("weather"), key=lambda s: s.entity_id)
    entities = [s for s in entities if s.state not in SKIP_STATES]
    if not entities:
        return []
    state = entities[0]
    unit = state.attributes.get("temperature_unit") or "°"
    condition = CONDITION_WORDS.get(state.state, state.state.replace("_", " "))
    sentence = f"Outside it is {condition}"
    temp = _round_temp(state.attributes.get("temperature"))
    if temp is not None:
        sentence += f" and {temp}{unit}"
    sentence += "."
    sentences = [sentence]

    try:
        response = await hass.services.async_call(
            "weather",
            "get_forecasts",
            {"type": "daily", "entity_id": state.entity_id},
            blocking=True,
            return_response=True,
        )
        forecast = (response or {}).get(state.entity_id, {}).get("forecast") or []
    except Exception:  # forecast is a bonus, never a failure
        forecast = []
    if forecast:
        today = forecast[0]
        high = _round_temp(today.get("temperature"))
        low = _round_temp(today.get("templow"))
        cond = CONDITION_WORDS.get(str(today.get("condition")), None)
        parts = []
        if cond:
            parts.append(cond)
        if high is not None and low is not None:
            parts.append(f"a high of {high}{unit} and a low of {low}{unit}")
        elif high is not None:
            parts.append(f"a high of {high}{unit}")
        precip = today.get("precipitation_probability")
        try:
            if precip is not None and float(precip) >= 30:
                parts.append(f"a {round(float(precip))}% chance of precipitation")
        except (TypeError, ValueError):
            pass
        if parts:
            sentences.append(f"Today expect {join_names(parts)}.")
    return sentences


def _format_event_time(event: dict) -> str:
    start = str(event.get("start") or "")
    # An all-day event's start is a bare date; a timed one is a full datetime.
    if len(start) == 10:
        return "All day"
    parsed = dt_util.parse_datetime(start)
    if parsed is None:
        return ""
    return dt_util.as_local(parsed).strftime("%-I:%M %p")


async def _calendar_sentences(hass: HomeAssistant) -> list[str]:
    calendars = sorted(
        s.entity_id
        for s in hass.states.async_all("calendar")
        if s.state not in SKIP_STATES
    )
    if not calendars:
        return []
    now = dt_util.now()
    end = now.replace(hour=23, minute=59, second=59)
    try:
        response = await hass.services.async_call(
            "calendar",
            "get_events",
            {
                "entity_id": calendars,
                "start_date_time": now.isoformat(),
                "end_date_time": end.isoformat(),
            },
            blocking=True,
            return_response=True,
        )
    except Exception:
        return []
    events = []
    for entity_id, payload in (response or {}).items():
        for event in payload.get("events") or []:
            events.append((str(event.get("start") or ""), event))
    if not events:
        return ["The calendar is clear for the rest of the day."]
    events.sort(key=lambda pair: pair[0])
    lines = []
    for _, event in events[:MAX_EVENTS]:
        summary = str(event.get("summary") or "Busy").strip()
        when = _format_event_time(event)
        lines.append(f"{when} — {summary}" if when else summary)
    count = len(events)
    plural = "item" if count == 1 else "items"
    header = f"On the calendar today, {count} {plural}: " + "; ".join(lines) + "."
    if count > MAX_EVENTS:
        header += f" (and {count - MAX_EVENTS} more)"
    return [header]


def _people_sentences(hass: HomeAssistant) -> list[str]:
    people = sorted(hass.states.async_all("person"), key=lambda s: _friendly(s))
    if not people:
        return []
    home = [_friendly(p) for p in people if p.state == "home"]
    away = [_friendly(p) for p in people if p.state not in SKIP_STATES and p.state != "home"]
    sentences = []
    if home and away:
        verb_h = "is" if len(home) == 1 else "are"
        verb_a = "is" if len(away) == 1 else "are"
        sentences.append(
            f"{join_names(home)} {verb_h} home; {join_names(away)} {verb_a} out."
        )
    elif home:
        sentences.append(
            f"{join_names(home)} {'is' if len(home) == 1 else 'are'} home."
        )
    elif away:
        sentences.append(
            f"{join_names(away)} {'is' if len(away) == 1 else 'are'} out."
        )
    return sentences


def _house_sentences(hass: HomeAssistant) -> list[str]:
    sentences = []

    open_things = [
        _friendly(s)
        for s in hass.states.async_all("binary_sensor")
        if s.attributes.get("device_class") in OPEN_CLASSES and s.state == "on"
    ]
    covers_open = [
        _friendly(s)
        for s in hass.states.async_all("cover")
        if s.attributes.get("device_class") in {"garage", "door", "gate"}
        and s.state == "open"
    ]
    open_things += covers_open
    if open_things:
        shown = open_things[:MAX_NAMED_ITEMS]
        verb = "is" if len(open_things) == 1 else "are"
        sentence = f"{join_names(shown)} {verb} open"
        if len(open_things) > len(shown):
            sentence += f" (and {len(open_things) - len(shown)} more)"
        sentences.append(sentence + ".")
    else:
        sentences.append("Doors and windows are closed.")

    unlocked = [
        _friendly(s) for s in hass.states.async_all("lock") if s.state == "unlocked"
    ]
    if unlocked:
        verb = "is" if len(unlocked) == 1 else "are"
        sentences.append(f"{join_names(unlocked[:MAX_NAMED_ITEMS])} {verb} unlocked.")

    lights_on = [s for s in hass.states.async_all("light") if s.state == "on"]
    if lights_on:
        if len(lights_on) <= 3:
            names = join_names([_friendly(s) for s in lights_on])
            verb = "is" if len(lights_on) == 1 else "are"
            sentences.append(f"{names} {verb} on.")
        else:
            sentences.append(f"{len(lights_on)} lights are on.")

    climates = [
        s
        for s in sorted(hass.states.async_all("climate"), key=lambda s: s.entity_id)
        if s.state not in SKIP_STATES
    ]
    for climate in climates[:2]:
        current = _round_temp(climate.attributes.get("current_temperature"))
        target = _round_temp(climate.attributes.get("temperature"))
        name = _friendly(climate)
        if current is not None and target is not None and climate.state != "off":
            sentences.append(f"{name} reads {current}°, set to {target}°.")
        elif current is not None:
            sentences.append(f"{name} reads {current}°.")
    return sentences


def _attention_sentences(hass: HomeAssistant, battery_threshold: int) -> list[str]:
    items = []

    low_batteries = []
    for state in hass.states.async_all("sensor"):
        if state.attributes.get("device_class") != "battery":
            continue
        try:
            level = float(state.state)
        except (TypeError, ValueError):
            continue
        if level <= battery_threshold:
            low_batteries.append(f"{_friendly(state)} ({round(level)}%)")
    low_batteries += [
        f"{_friendly(s)} (low)"
        for s in hass.states.async_all("binary_sensor")
        if s.attributes.get("device_class") == "battery" and s.state == "on"
    ]
    if low_batteries:
        shown = low_batteries[:MAX_NAMED_ITEMS]
        noun = "battery needs" if len(low_batteries) == 1 else "batteries need"
        items.append(f"{join_names(shown)} — {noun} attention")

    updates = [s for s in hass.states.async_all("update") if s.state == "on"]
    if updates:
        noun = "update is" if len(updates) == 1 else "updates are"
        items.append(f"{len(updates)} {noun} waiting")

    watched_domains = ("light", "switch", "lock", "climate", "cover", "media_player")
    unresponsive = sum(
        1
        for domain in watched_domains
        for s in hass.states.async_all(domain)
        if s.state == "unavailable"
    )
    if unresponsive:
        noun = "device is" if unresponsive == 1 else "devices are"
        items.append(f"{unresponsive} {noun} not responding")

    if not items:
        return []
    return ["Worth a look: " + "; ".join(items) + "."]


def _closing(now) -> str:
    part = _part_of_day(now.hour)
    if part == "morning":
        return "Have a good morning."
    if part == "afternoon":
        return "Enjoy the rest of the afternoon."
    return "Have a quiet evening."


async def async_compose(hass: HomeAssistant, options: dict) -> str:
    """Build the full briefing text from the current state machine."""
    opts = {**DEFAULT_OPTIONS, **(options or {})}
    now = dt_util.now()
    paragraphs: list[list[str]] = [[_greeting(now)]]

    if opts[CONF_INCLUDE_WEATHER]:
        try:
            paragraphs.append(await _weather_sentences(hass))
        except Exception:
            _LOGGER.exception("Weather section failed; skipping it")
    if opts[CONF_INCLUDE_CALENDAR]:
        try:
            paragraphs.append(await _calendar_sentences(hass))
        except Exception:
            _LOGGER.exception("Calendar section failed; skipping it")
    if opts[CONF_INCLUDE_PEOPLE]:
        paragraphs.append(_people_sentences(hass))
    if opts[CONF_INCLUDE_HOUSE]:
        paragraphs.append(_house_sentences(hass))
    if opts[CONF_INCLUDE_ATTENTION]:
        paragraphs.append(
            _attention_sentences(hass, int(opts[CONF_BATTERY_THRESHOLD]))
        )
    paragraphs.append([_closing(now)])

    return "\n\n".join(
        " ".join(sentences) for sentences in paragraphs if sentences
    )
