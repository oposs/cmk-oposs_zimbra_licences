"""Check helpers of the Zimbra Licenses check plugin."""

import time
from collections.abc import Iterable, Mapping

from cmk.agent_based.v2 import CheckResult, Metric, Result, State, check_levels, render
from cmk_addons.plugins.oposs_zimbra_licences.lib.domain_metrics import (
    METRIC_PREFIX,
    domain_metric,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    CLASSES,
    Account,
    Section,
    class_counts,
    other_classes,
)

DATA_AGE_DEFAULT = ("fixed", (93600.0, 172800.0))
NO_LEVELS = ("no_levels", None)

EXPORT_OFF_TEXT = (
    "ZURT CSV export is switched off (account.level.data=false in zurt.properties)"
)


def data_time_text(mtime: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime))


def source_blocked(section: Section) -> bool:
    """True when the section carries no usable counts (error, export off, no file)."""
    return bool(
        section.error
        or section.account_level_data is False
        or section.file_mtime is None
    )


def check_source(
    section: Section, age_levels
) -> tuple[list[Result | Metric], bool]:
    """Evaluate error, export switch and data age.

    The bool says whether count metrics may be written.
    """
    if source_blocked(section):
        if section.error:
            return [Result(state=State.CRIT, summary=str(section.error))], False
        if section.account_level_data is False:
            return [Result(state=State.CRIT, summary=EXPORT_OFF_TEXT)], False
        return [Result(state=State.CRIT, summary="no data file")], False

    results = list(
        check_levels(
            max(0.0, section.now - section.file_mtime),
            levels_upper=age_levels,
            metric_name=METRIC_PREFIX + "data_age",
            label="Data age",
            render_func=render.timespan,
        )
    )
    if section.skipped_rows > 0:
        results.append(
            Result(
                state=State.WARN,
                summary=(
                    f"{section.skipped_rows} rows of {section.file} could not be read, "
                    "counts may be incomplete"
                ),
            )
        )
    too_old = any(isinstance(r, Result) and r.state == State.CRIT for r in results)
    return results, not too_old


def counts_text(counts: Mapping[str, int]) -> str:
    other = f", other {counts['other']}" if counts["other"] > 0 else ""
    return (
        f"BE {counts['be']}, PE {counts['pe']}, SE {counts['se']}{other}, "
        f"total {counts['total']}"
    )


def check_counts(
    counts: Mapping[str, int], params: Mapping, with_metrics: bool, mtime: float
) -> CheckResult:
    yield Result(
        state=State.OK,
        summary=f"{counts_text(counts)} (data from {data_time_text(mtime)})",
    )
    for key in ("be", "pe", "se", "total"):
        yield from check_levels(
            counts[key],
            levels_upper=params.get(f"levels_{key}", NO_LEVELS),
            metric_name=METRIC_PREFIX + key if with_metrics else None,
            label=key.upper() if key != "total" else "Total",
            render_func=str,
            notice_only=True,
        )
    if with_metrics and counts.get("other", 0) > 0:
        yield Metric(METRIC_PREFIX + "other", counts["other"])


def check_other_classes(
    counts: Mapping[str, int], accounts: Iterable[Account]
) -> CheckResult:
    """Name the classes outside BE/PE/SE; WARN, as such accounts cannot be billed."""
    other = counts.get("other", 0)
    if other <= 0:
        return
    names = ", ".join(other_classes(accounts))
    yield Result(state=State.OK, notice=f"Other classes: {names}")
    yield Result(
        state=State.WARN,
        summary=f"{other} accounts without a known licence class: {names}",
    )


def check_domains(accounts: Iterable[Account], with_metrics: bool) -> CheckResult:
    """One line per domain in the details, and the metrics of its graph."""
    by_domain: dict[str, list[Account]] = {}
    for account in accounts:
        by_domain.setdefault(account.domain, []).append(account)
    for domain, members in sorted(by_domain.items()):
        counts = class_counts(members)
        yield Result(
            state=State.OK, notice=f"{domain or '(empty)'}: {counts_text(counts)}"
        )
        if not with_metrics or not domain:
            continue
        for key in CLASSES:
            yield Metric(domain_metric(domain, key), counts[key])
        if counts["other"] > 0:
            yield Metric(domain_metric(domain, "other"), counts["other"])
