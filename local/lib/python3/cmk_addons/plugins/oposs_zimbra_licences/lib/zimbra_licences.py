"""Parse the ZURT section of the oposs_zimbra_licences agent plugin and aggregate it.

Pure library: no Checkmk imports, so the check plugins and the tests can share it.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

CLASSES = ("be", "bep", "pe", "se")

CLASS_TITLES = {
    "be": "Business Email Edition",
    "bep": "Business Email Edition Plus",
    "pe": "Professional Edition",
    "se": "Standard Edition",
}

# Licensed on top of the edition, so these accounts are in a class as well.
EWS_COLUMN = "zimbraFeatureEwsEnabled"
EWS_TITLE = "Outlook (EWS)"

EMPTY_CLASS = "(no class)"


@dataclass(frozen=True)
class Account:
    domain: str
    licence_class: str
    cos: str
    flags: str


@dataclass(frozen=True)
class Section:
    file: str | None
    file_mtime: float | None
    now: float
    account_level_data: bool | None
    zurt_version: str | None
    features: tuple[str, ...]
    accounts: tuple[Account, ...]
    skipped_rows: int
    error: str | None


def _opt_number(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def parse_section(string_table: list[list[str]]) -> Section | None:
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


def class_counts(accounts: Iterable[Account]) -> dict[str, int]:
    """Accounts per licence class; the total includes those of unknown classes."""
    counts = Counter(a.licence_class.lower() for a in accounts)
    result = {name: counts[name] for name in CLASSES}
    result["total"] = sum(counts.values())
    return result


def unknown_classes(accounts: Iterable[Account]) -> dict[str, int]:
    """Accounts per class outside CLASSES, by the code ZURT uses."""
    counts = Counter(
        a.licence_class or EMPTY_CLASS
        for a in accounts
        if a.licence_class.lower() not in CLASSES
    )
    return dict(sorted(counts.items()))


def ews_count(section: Section, accounts: Iterable[Account]) -> int | None:
    """Accounts with Exchange Web Services; None if ZURT does not report them."""
    if EWS_COLUMN not in section.features:
        return None
    index = section.features.index(EWS_COLUMN)
    return sum(1 for a in accounts if a.flags[index : index + 1] == "1")


def domains(section: Section) -> list[str]:
    return sorted({a.domain for a in section.accounts})
