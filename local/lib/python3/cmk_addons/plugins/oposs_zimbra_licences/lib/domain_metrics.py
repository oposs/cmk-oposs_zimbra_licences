"""Metric names per domain, and the list of domains the graphs are built from.

Checkmk draws a graph only for metric names it knows when the web interface
starts. The check therefore keeps the domains it has seen in a file of the
site, and the graphing module defines one graph for each of them.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Iterable
from pathlib import Path

METRIC_PREFIX = "oposs_zimbra_licences_"
STORE = Path("var/check_mk/oposs_zimbra_licences/domains.json")


def domain_prefix(domain: str) -> str:
    """Common part of a domain's metric names, without characters Checkmk rejects."""
    return METRIC_PREFIX + "domain_" + re.sub(r"[^a-z0-9._-]", "_", domain.lower())


def domain_metric(domain: str, key: str) -> str:
    return f"{domain_prefix(domain)}_{key}"


def _store_path() -> Path | None:
    root = os.environ.get("OMD_ROOT")
    return Path(root) / STORE if root else None


def load_domains() -> list[str]:
    """Return the stored domains; an absent or broken file counts as empty."""
    path = _store_path()
    if path is None:
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return sorted({d for d in data if isinstance(d, str) and d})


def remember_domains(names: Iterable[str]) -> None:
    """Add new domains to the file. Domains stay in it, so old graphs stay readable.

    Raises OSError if the file cannot be written.
    """
    path = _store_path()
    if path is None:
        return
    known = set(load_domains())
    wanted = known | {name for name in names if name}
    if wanted == known:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    # Checks run in several processes: replace the file in one step.
    handle, tmp = tempfile.mkstemp(dir=path.parent, prefix=".domains-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(sorted(wanted), out, indent=1)
        os.replace(tmp, path)
    except OSError:
        Path(tmp).unlink(missing_ok=True)
        raise
