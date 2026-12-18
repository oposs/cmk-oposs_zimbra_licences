#!/usr/bin/env python3
"""Agent section and checks for the Zimbra licence counts (ZURT export)."""

import re
from typing import Sequence

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Result,
    Service,
    State,
)

from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_checks import (
    DATA_AGE_DEFAULT,
    NO_LEVELS,
    check_counts,
    check_other_classes,
    check_features,
    check_source,
    source_blocked,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    FEATURE_SHORT_NAMES,
    class_counts,
    coses,
    domains,
    parse_section,
)

agent_section_oposs_zimbra_licences = AgentSection(
    name="oposs_zimbra_licences",
    parse_function=parse_section,
)


def discover_oposs_zimbra_licences_summary(section) -> DiscoveryResult:
    if section is not None:
        yield Service()


def check_oposs_zimbra_licences_summary(params, section) -> CheckResult:
    source_results, with_metrics = check_source(
        section, params.get("data_age", DATA_AGE_DEFAULT)
    )
    if source_blocked(section):
        yield from source_results
        return

    counts = class_counts(section.accounts)
    yield from check_counts(counts, params, with_metrics, section.file_mtime)
    yield from source_results

    yield from check_other_classes(counts, section.accounts, warn=True)
    yield Result(
        state=State.OK,
        notice="ZURT version %s, file %s" % (section.zurt_version, section.file),
    )
    if section.account_level_data is None:
        yield Result(
            state=State.OK,
            notice="account.level.data not found in zurt.properties",
        )
    yield from check_features(
        section,
        section.accounts,
        params.get("features", list(FEATURE_SHORT_NAMES.values())),
        with_metrics,
    )


check_plugin_oposs_zimbra_licences_summary = CheckPlugin(
    name="oposs_zimbra_licences_summary",
    service_name="Zimbra Licences Summary",
    sections=["oposs_zimbra_licences"],
    discovery_function=discover_oposs_zimbra_licences_summary,
    check_function=check_oposs_zimbra_licences_summary,
    check_ruleset_name="oposs_zimbra_licences_summary",
    check_default_parameters={
        "data_age": DATA_AGE_DEFAULT,
        "levels_be": NO_LEVELS,
        "levels_pe": NO_LEVELS,
        "levels_se": NO_LEVELS,
        "levels_total": NO_LEVELS,
        "features": list(FEATURE_SHORT_NAMES.values()),
    },
)


DISCOVERY_DEFAULTS = {
    "domains": True,
    "domain_include": [],
    "domain_exclude": [],
    "cos": True,
    "cos_include": [],
    "cos_exclude": [],
}


def _matches(pattern: str, name: str) -> bool:
    """An invalid pattern matches nothing, so one bad rule cannot break discovery."""
    try:
        return re.match(pattern, name) is not None
    except re.error:
        return False


def _wanted(name: str, include: Sequence[str], exclude: Sequence[str]) -> bool:
    """Empty include means all; exclude wins."""
    if any(_matches(pattern, name) for pattern in exclude):
        return False
    return not include or any(_matches(pattern, name) for pattern in include)


def _discover(section, names, switch, include, exclude, params) -> DiscoveryResult:
    if section is None or not params.get(switch, True):
        return
    for name in names(section):
        if _wanted(name, params.get(include, []), params.get(exclude, [])):
            yield Service(item=name)


def discover_oposs_zimbra_licences_domain(params, section) -> DiscoveryResult:
    yield from _discover(
        section, domains, "domains", "domain_include", "domain_exclude", params
    )


def discover_oposs_zimbra_licences_cos(params, section) -> DiscoveryResult:
    yield from _discover(section, coses, "cos", "cos_include", "cos_exclude", params)


def check_oposs_zimbra_licences_domain(item, params, section) -> CheckResult:
    source_results, with_metrics = check_source(
        section, params.get("data_age", DATA_AGE_DEFAULT)
    )
    if source_blocked(section):
        yield from source_results
        return
    accounts = [a for a in section.accounts if a.domain == item]
    if not accounts:
        yield Result(state=State.CRIT, summary="domain not found in ZURT data")
        return
    counts = class_counts(accounts)
    yield from check_counts(counts, params, with_metrics, section.file_mtime)
    yield from source_results
    yield from check_other_classes(counts, accounts, warn=True)
    yield from check_features(
        section, accounts, params.get("features", []), with_metrics
    )


def check_oposs_zimbra_licences_cos(item, params, section) -> CheckResult:
    source_results, with_metrics = check_source(
        section, params.get("data_age", DATA_AGE_DEFAULT)
    )
    if source_blocked(section):
        yield from source_results
        return
    accounts = [a for a in section.accounts if a.cos == item]
    if not accounts:
        yield Result(state=State.CRIT, summary="COS not found in ZURT data")
        return
    counts = class_counts(accounts)
    yield from check_counts(counts, params, with_metrics, section.file_mtime)
    yield from source_results
    yield from check_other_classes(counts, accounts, warn=False)


check_plugin_oposs_zimbra_licences_domain = CheckPlugin(
    name="oposs_zimbra_licences_domain",
    service_name="Zimbra Licences %s",
    sections=["oposs_zimbra_licences"],
    discovery_function=discover_oposs_zimbra_licences_domain,
    discovery_ruleset_name="oposs_zimbra_licences_discovery",
    discovery_default_parameters=DISCOVERY_DEFAULTS,
    check_function=check_oposs_zimbra_licences_domain,
    check_ruleset_name="oposs_zimbra_licences_domain",
    check_default_parameters={
        "data_age": DATA_AGE_DEFAULT,
        "levels_be": NO_LEVELS,
        "levels_pe": NO_LEVELS,
        "levels_se": NO_LEVELS,
        "levels_total": NO_LEVELS,
        "features": [],
    },
)

check_plugin_oposs_zimbra_licences_cos = CheckPlugin(
    name="oposs_zimbra_licences_cos",
    service_name="Zimbra COS %s",
    sections=["oposs_zimbra_licences"],
    discovery_function=discover_oposs_zimbra_licences_cos,
    discovery_ruleset_name="oposs_zimbra_licences_discovery",
    discovery_default_parameters=DISCOVERY_DEFAULTS,
    check_function=check_oposs_zimbra_licences_cos,
    check_ruleset_name="oposs_zimbra_licences_cos",
    check_default_parameters={
        "data_age": DATA_AGE_DEFAULT,
        "levels_be": NO_LEVELS,
        "levels_pe": NO_LEVELS,
        "levels_se": NO_LEVELS,
        "levels_total": NO_LEVELS,
    },
)
