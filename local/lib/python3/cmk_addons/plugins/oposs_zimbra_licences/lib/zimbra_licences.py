#!/usr/bin/env python3
"""Parse the ZURT section of the oposs_zimbra_licences agent plugin and aggregate it.

Pure library: no Checkmk imports, so the check plugins and the tests can share it.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

CLASSES = ("be", "pe", "se")

# The 18 ZURT feature columns, in the order the agent reports them.
FEATURE_SHORT_NAMES = {
    "zimbraFeatureMAPIConnectorEnabled": "mapi",
    "zimbraFeatureMobileSyncEnabled": "mobile_sync",
    "zimbraArchiveEnabled": "archive",
    "zimbraFeatureConversationsEnabled": "conversations",
    "zimbraFeatureTaggingEnabled": "tagging",
    "zimbraFeatureAdvancedSearchEnabled": "advanced_search",
    "zimbraAttachmentsIndexingEnabled": "attachments_indexing",
    "zimbraFeatureViewInHtmlEnabled": "view_in_html",
    "zimbraFeatureGroupCalendarEnabled": "group_calendar",
    "zimbraFreebusyExchangeURL": "freebusy_exchange",
    "zimbraFeatureSharingEnabled": "sharing",
    "zimbraFeatureTasksEnabled": "tasks",
    "zimbraFeatureBriefcasesEnabled": "briefcases",
    "zimbraFeatureSMIMEEnabled": "smime",
    "zimbraFeatureVoiceEnabled": "voice",
    "zimbraFeatureManageZimlets": "manage_zimlets",
    "zimbraFeatureCalendarEnabled": "calendar",
    "zimbraFeatureEwsEnabled": "ews",
}

EMPTY_CLASS = "(empty)"


@dataclass(frozen=True)
class Account:
    domain: str
    licence_class: str
    cos: str
    flags: str


@dataclass(frozen=True)
class Section:
    file: Optional[str]
    file_mtime: Optional[float]
    now: float
    account_level_data: Optional[bool]
    zurt_version: Optional[str]
    features: Tuple[str, ...]
    accounts: Tuple[Account, ...]
    skipped_rows: int
    error: Optional[str]


def _opt_number(value) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def parse_section(string_table: list[list[str]]) -> Optional[Section]:
    """Return the section, or None for an empty table, bad JSON or an unknown format."""
    if not string_table or not string_table[0]:
        return None
    try:
        data = json.loads(string_table[0][0])
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get("format") != 1:
        return None

    now = _opt_number(data.get("now"))
    if now is None:
        return None

    accounts = []
    for row in data.get("rows") or []:
        if isinstance(row, list) and len(row) == 4:
            accounts.append(Account(*(str(item) for item in row)))

    account_level = data.get("account_level_data")
    skipped = data.get("skipped_rows")
    return Section(
        file=data.get("file"),
        file_mtime=_opt_number(data.get("file_mtime")),
        now=now,
        account_level_data=account_level if isinstance(account_level, bool) else None,
        zurt_version=data.get("zurt_version"),
        features=tuple(str(f) for f in data.get("features") or []),
        accounts=tuple(accounts),
        skipped_rows=skipped if isinstance(skipped, int) and not isinstance(skipped, bool) else 0,
        error=data.get("error"),
    )


def _class_key(account: Account) -> str:
    key = account.licence_class.strip().lower()
    return key if key in CLASSES else "other"


def class_counts(accounts: Iterable[Account]) -> dict[str, int]:
    counts = Counter(_class_key(a) for a in accounts)
    result = {name: counts[name] for name in CLASSES}
    result["other"] = counts["other"]
    result["total"] = sum(counts.values())
    return result


def other_classes(accounts: Iterable[Account]) -> list[str]:
    """Distinct class values outside BE/PE/SE, sorted; an empty value shows as '(empty)'."""
    return sorted(
        {a.licence_class or EMPTY_CLASS for a in accounts if _class_key(a) == "other"}
    )


def feature_short_name(column: str) -> str:
    known = FEATURE_SHORT_NAMES.get(column)
    if known is not None:
        return known
    name = column
    if name.startswith("zimbra"):
        name = name[len("zimbra"):]
    if name.startswith("Feature"):
        name = name[len("Feature"):]
    if name.endswith("Enabled"):
        name = name[: -len("Enabled")]
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name)
    return name.lower()


def feature_counts(section: Section, accounts: Iterable[Account]) -> dict[str, int]:
    """Short feature name -> number of accounts whose flag for it is '1'."""
    accounts = list(accounts)
    return {
        feature_short_name(column): sum(
            1 for a in accounts if index < len(a.flags) and a.flags[index] == "1"
        )
        for index, column in enumerate(section.features)
    }


def domains(section: Section) -> list[str]:
    return sorted({a.domain for a in section.accounts})


def coses(section: Section) -> list[str]:
    return sorted({a.cos for a in section.accounts})
