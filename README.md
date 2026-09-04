# Household Briefing for Home Assistant

A plain-English briefing of your whole household — weather, today's calendar,
who's home, what's open, unlocked, or left on, and what needs attention —
composed entirely from the entities you already have.

No cloud. No API keys. No LLM. No subscription. It reads your local state
machine and writes sentences. Nothing leaves your network.

```text
Good morning. It is Friday, September 4.

Outside it is partly cloudy and 61°F. Today expect sunny skies, a high of
74°F and a low of 55°F.

On the calendar today, 3 items: 8:15 AM — School drop-off; 12:00 PM — Dentist
(Alex); 6:30 PM — Soccer practice.

Alex and Jordan are home; Sam is out.

The garage door is open. The back door is unlocked. 4 lights are on.
Downstairs reads 71°, set to 68°.

Worth a look: Front Door Sensor (8%) — battery needs attention; 2 updates
are waiting.

Have a good morning.
```

You automated the house. This is the part where the rest of the family can
finally *read* it — on a phone, a dashboard, a speaker, or a sticky-note-sized
notification — without learning what a `binary_sensor` is.

## What you get

- **`household_briefing.generate`** — a service that composes a fresh briefing
  on demand. Call it from any automation, script, or the Developer Tools. It
  returns the text as response data, so you can pipe it straight into a
  notification or TTS call.
- **`sensor.household_briefing`** — timestamp of the latest briefing, with the
  full text in its `briefing` attribute for dashboards and templates.
- **`household_briefing_generated`** — an event carrying the text, so several
  automations can react to one briefing.

Sections (each can be toggled off in Options):

| Section | What it reads |
|---|---|
| Weather | Your first `weather` entity, plus today's forecast |
| Calendar | Today's remaining events across all `calendar` entities |
| People | `person` entities — who is home, who is out |
| Around the house | Open doors/windows/garages, unlocked locks, lights on, thermostats |
| Worth a look | Low batteries (threshold configurable), pending updates, unresponsive devices |

Everything is assembled deterministically — the same states always produce the
same sentences. It works on a fresh install and it works on 2,000 entities.

## Install

**HACS (recommended):** HACS → three-dot menu → *Custom repositories* → add
`https://github.com/archieboy-holdings/ha-household-briefing` as an *Integration* →
install **Household Briefing** → restart Home Assistant.

**Manual:** copy `custom_components/household_briefing/` into your `config/custom_components/`
directory and restart.

Then: **Settings → Devices & Services → Add Integration → Household Briefing.**
There is nothing to configure. Options (section toggles, battery threshold,
notification behavior) live on the integration card afterwards.

## Use it

The classic setup — a 7:00 AM briefing to your phone and the kitchen speaker —
is in [`examples/morning_briefing.yaml`](examples/morning_briefing.yaml). The
short version:

```yaml
triggers:
  - trigger: time
    at: "07:00:00"
actions:
  - action: household_briefing.generate
    response_variable: briefing
  - action: notify.mobile_app_your_phone
    data:
      title: "Household Briefing"
      message: "{{ briefing.briefing }}"
```

Dashboard card:

```yaml
type: markdown
content: "{{ state_attr('sensor.household_briefing', 'briefing') }}"
```

## Privacy

The integration makes **zero network calls**. It calls two Home Assistant
services (`weather.get_forecasts`, `calendar.get_events`) against your own
entities and reads the rest from the local state machine. If those entities
are cloud-backed, that's between you and them — this integration adds no new
egress, telemetry, or phone-home of any kind.

## Who made this, and why it's free

We're [Archieboy Holdings](https://archieboy.com), the company behind
[PrivateChief](https://www.privatechief.com/personal?utm_source=github&utm_medium=readme&utm_campaign=ha-briefing)
— a managed, private AI Chief of Staff for households, which runs Home
Assistant as its device layer. The founder's origin story is one many people
here will recognize: he automated most of the house, and his family could
operate none of it.

This integration is the free, self-hosted taste of one PrivateChief feature —
the morning briefing — released under MIT because the Home Assistant community
is where we came from. The managed product adds a named Chief who doesn't just
read the house but *runs* it: follow-through on tasks, email and calls,
projects, household books. If you're the person who set up Home Assistant for
your family, you don't need it. If you'd rather someone else were — that's
[the pitch](https://www.privatechief.com/personal?utm_source=github&utm_medium=readme&utm_campaign=ha-briefing),
and this README is the only place you'll see it. The integration itself will
never advertise, nag, or phone home.

Issues and PRs welcome. MIT licensed.
