"""Parse the ZURT section of the oposs_zimbra_licences agent plugin and aggregate it.

Pure library: no Checkmk imports, so the check plugins and the tests can share it.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

CLASSES = ("be", "pe", "se")

EMPTY_CLASS = "(empty)"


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


def domains(section: Section) -> list[str]:
    return sorted({a.domain for a in section.accounts})
