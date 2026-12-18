"""Check helpers of the Zimbra Licenses check plugin."""

import time
from collections.abc import Iterable, Mapping

from cmk.agent_based.v2 import CheckResult, Metric, Result, State, check_levels, render
from cmk_addons.plugins.oposs_zimbra_licences.lib.domain_metrics import (
    METRIC_PREFIX,
    domain_metric,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    CLASS_TITLES,
    CLASSES,
    EWS_TITLE,
    Account,
    Section,
    class_counts,
    ews_count,
    unknown_classes,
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


def counts_text(
    accounts: Iterable[Account], ews: int | None, zeros: bool = True
) -> str:
    accounts = list(accounts)
    counts = class_counts(accounts)
    parts = [
        f"{title} {counts[key]}"
        for key, title in CLASS_TITLES.items()
        if counts[key] > 0 or (zeros and key != "bep")
    ]
    # A class the plugin does not know shows with ZURT's code, so that the
    # numbers still add up to the total.
    parts += [f"{code} {number}" for code, number in unknown_classes(accounts).items()]
    parts.append(f"total {counts['total']}")
    if ews is not None and (zeros or ews > 0):
        parts.append(f"{EWS_TITLE} {ews}")
    return ", ".join(parts)


def check_counts(
    accounts: Iterable[Account],
    ews: int | None,
    params: Mapping,
    with_metrics: bool,
    mtime: float,
) -> CheckResult:
    yield Result(
        state=State.OK,
        summary=f"{counts_text(accounts, ews)} (data from {data_time_text(mtime)})",
    )
    counts = class_counts(accounts)
    for key in (*CLASSES, "total"):
        yield from check_levels(
            counts[key],
            levels_upper=params.get(f"levels_{key}", NO_LEVELS),
            metric_name=METRIC_PREFIX + key if with_metrics else None,
            label=CLASS_TITLES.get(key, "Total"),
            render_func=str,
            notice_only=True,
        )
    if with_metrics and ews is not None:
        yield Metric(METRIC_PREFIX + "ews", ews)


def check_domains(section: Section, with_metrics: bool) -> CheckResult:
    """One line per domain in the details, and the metrics of its graph."""
    by_domain: dict[str, list[Account]] = {}
    for account in section.accounts:
        by_domain.setdefault(account.domain, []).append(account)
    for domain, members in sorted(by_domain.items()):
        counts = class_counts(members)
        ews = ews_count(section, members)
        yield Result(
            state=State.OK,
            notice=f"{domain or '(empty)'}: {counts_text(members, ews, zeros=False)}",
        )
        if not with_metrics or not domain:
            continue
        for key in CLASSES:
            yield Metric(domain_metric(domain, key), counts[key])
        if ews is not None:
            yield Metric(domain_metric(domain, "ews"), ews)
