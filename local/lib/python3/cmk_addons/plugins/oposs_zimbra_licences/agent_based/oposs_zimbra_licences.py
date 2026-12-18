"""Agent section and check for the Zimbra licence counts (ZURT export)."""

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Result,
    Service,
    State,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.domain_metrics import remember_domains
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_checks import (
    DATA_AGE_DEFAULT,
    NO_LEVELS,
    check_counts,
    check_domains,
    check_other_classes,
    check_source,
    source_blocked,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    class_counts,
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

    yield from check_other_classes(counts, section.accounts)
    yield Result(
        state=State.OK,
        notice=f"ZURT version {section.zurt_version}, file {section.file}",
    )
    if section.account_level_data is None:
        yield Result(
            state=State.OK,
            notice="account.level.data not found in zurt.properties",
        )
    yield from check_domains(section.accounts, with_metrics)
    try:
        remember_domains(domains(section))
    except OSError as exc:
        yield Result(
            state=State.OK,
            notice=f"Cannot store the domains for the graphs: {exc}",
        )


check_plugin_oposs_zimbra_licences_summary = CheckPlugin(
    name="oposs_zimbra_licences_summary",
    service_name="Zimbra Licenses",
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
    },
)
