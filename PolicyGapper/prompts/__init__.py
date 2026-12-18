"""Render the three Appendix A templates for the ten independent Gemini calls."""
from pathlib import Path
from string import Template


_ROOT = Path(__file__).resolve().parent

_ACTIVITIES = {
    "Collection": {
        "activity": "collection",
        "declaration": "collected",
        "array": "collectedData",
        "transfer": "collected or transmitted off-device",
        "references": """- Gathering or transmitting personal data through user input, sensors, storage, logs, analytics, cookies, SDKs or WebViews.
- Terms such as "collect", "gather", "obtain", "receive", "access" or "read".
Include conditional ("we may collect"), optional and consent-based collection.
Exclude pure sharing, retention or deletion clauses without collection references.""",
    },
    "Share": {
        "activity": "sharing",
        "declaration": "shared",
        "array": "sharedData",
        "transfer": "shared with a third party on or off the device",
        "references": """- Transfers to third parties, partners, advertisers or service providers, including app-to-app and server-to-server transfers.
- Terms such as "shared", "transferred", "transmitted", "sent" or "disclosed".
Include external parties accessing, receiving or collecting data through analytics, advertising networks, tracking services, WebViews or SDKs.
Exclude internal processing, local storage or collection-only statements without external transfer or access.""",
    },
}

_GROUPS = {
    "DeviceData": {
        "group": "technical/performance data",
        "scope": (
            "App interactions, In-app search history, Installed apps, Other user-generated content, "
            "Other actions, Web browsing history, Crash logs, Diagnostics, Other app performance data, "
            "Device or other IDs"
        ),
        "focus": (
            '"Other user-generated content" includes bios, notes and open-ended responses. '
            '"Other actions" includes gameplay, likes and dialog choices.'
        ),
        "example": "Crash logs",
    },
    "PersonalInfo": {
        "group": "personal, financial, health, fitness or location data",
        "scope": (
            "Name, Email address, User IDs, Address, Phone number, Race and ethnicity, "
            "Political or religious beliefs, Sexual orientation, Other info, User payment info, "
            "Purchase history, Credit score, Other financial info, Health info, Fitness info, "
            "Approximate location, Precise location"
        ),
        "focus": (
            '"Other info" includes date of birth and gender identity. "Other financial info" includes '
            'salary and debts. "Email address" refers to the address itself.'
        ),
        "example": "Approximate location",
    },
    "UserGeneratedData": {
        "group": "user-generated data",
        "scope": (
            "Emails, SMS or MMS, Other in-app messages, Photos, Videos, Voice or sound recordings, "
            "Music files, Other audio files, Files and docs, Calendar events, Contacts"
        ),
        "focus": (
            '"Emails" refers to messages. An email address alone does not establish access to messages. '
            '"Other in-app messages" includes chat content. "Other audio files" includes other user-provided audio.'
        ),
        "example": "Photos",
    },
}


def _render(filename, **values):
    return Template((_ROOT / filename).read_text(encoding="utf-8")).substitute(values)


def _constraints(activity):
    name = _ACTIVITIES[activity]["activity"]
    return (_ROOT / "constraints" / f"{name}.txt").read_text(encoding="utf-8").strip()


def pre_prompt(activity):
    values = _ACTIVITIES[activity]
    return _render("preProccesing.txt", title=values["activity"].capitalize(), **values)


def analysis_prompt(activity, group):
    return _render("mainAnalysis.txt", constraints=_constraints(activity),
                   **_ACTIVITIES[activity], **_GROUPS[group])


def post_prompt(activity):
    values = _ACTIVITIES[activity]
    return _render("postProcessing.txt", title=values["declaration"].capitalize(),
                   constraints=_constraints(activity), **values)
