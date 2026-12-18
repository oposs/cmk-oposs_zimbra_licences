#!/usr/bin/env python3
"""Rulesets of the Zimbra licence checks: discovery and check parameters."""

from typing import Any

from cmk.rulesets.v1 import Help, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    DefaultValue,
    DictElement,
    Dictionary,
    Integer,
    LevelDirection,
    LevelsType,
    List,
    MatchingScope,
    MultipleChoice,
    MultipleChoiceElement,
    RegularExpression,
    SimpleLevels,
    TimeMagnitude,
    TimeSpan,
)
from cmk.rulesets.v1.rule_specs import (
    CheckParameters,
    DiscoveryParameters,
    HostAndItemCondition,
    HostCondition,
    Topic,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_checks import DATA_AGE_DEFAULT
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    FEATURE_SHORT_NAMES,
)


def _data_age() -> DictElement[Any]:
    return DictElement(
        parameter_form=SimpleLevels(
            title=Title("Upper levels for the age of the ZURT data"),
            help_text=Help(
                "Age of the ZURT CSV file on the Zimbra host. Default: WARN at 26 "
                "hours, CRIT at 48 hours."
            ),
            form_spec_template=TimeSpan(
                displayed_magnitudes=[TimeMagnitude.HOUR, TimeMagnitude.MINUTE]
            ),
            level_direction=LevelDirection.UPPER,
            prefill_fixed_levels=DefaultValue(DATA_AGE_DEFAULT[1]),
        ),
        required=False,
    )


def _count_levels(label: str) -> DictElement[Any]:
    return DictElement(
        parameter_form=SimpleLevels(
            title=Title("Upper levels for the number of %s accounts") % label,
            form_spec_template=Integer(),
            level_direction=LevelDirection.UPPER,
            prefill_levels_type=DefaultValue(LevelsType.NONE),
            prefill_fixed_levels=DefaultValue((0, 0)),
        ),
        required=False,
    )


def _features() -> DictElement[Any]:
    return DictElement(
        parameter_form=MultipleChoice(
            title=Title("Features to count"),
            help_text=Help(
                "Number of accounts with the feature enabled is written as a metric "
                "for each selected feature."
            ),
            elements=[
                MultipleChoiceElement(name=short, title=Title(column))
                for column, short in FEATURE_SHORT_NAMES.items()
            ],
            show_toggle_all=True,
            prefill=DefaultValue(tuple(FEATURE_SHORT_NAMES.values())),
        ),
        required=False,
    )


def _count_elements() -> dict[str, DictElement[Any]]:
    return {
        "data_age": _data_age(),
        "levels_be": _count_levels("BE"),
        "levels_pe": _count_levels("PE"),
        "levels_se": _count_levels("SE"),
        "levels_total": _count_levels("total"),
    }


def _summary_form() -> Dictionary:
    return Dictionary(elements={**_count_elements(), "features": _features()})


def _domain_form() -> Dictionary:
    # Per-domain features default to none; the summary service counts them all.
    features = _features()
    form = features.parameter_form
    domain_features = DictElement(
        parameter_form=MultipleChoice(
            title=form.title,
            help_text=form.help_text,
            elements=form.elements,
            show_toggle_all=True,
        ),
        required=False,
    )
    return Dictionary(elements={**_count_elements(), "features": domain_features})


def _cos_form() -> Dictionary:
    return Dictionary(elements=_count_elements())


def _pattern_list(title: str, help_text: str) -> DictElement[Any]:
    return DictElement(
        parameter_form=List(
            title=Title(title),
            help_text=Help(help_text),
            element_template=RegularExpression(
                predefined_help_text=MatchingScope.PREFIX
            ),
        ),
        required=False,
    )


def _discovery_form() -> Dictionary:
    return Dictionary(
        elements={
            "domains": DictElement(
                parameter_form=BooleanChoice(
                    title=Title("Discover a service per domain"),
                    prefill=DefaultValue(True),
                ),
                required=False,
            ),
            "domain_include": _pattern_list(
                "Domains to include",
                "Only domains matching one of these patterns are discovered. "
                "Empty: all domains.",
            ),
            "domain_exclude": _pattern_list(
                "Domains to exclude",
                "Domains matching one of these patterns are not discovered, "
                "even if they match an include pattern.",
            ),
            "cos": DictElement(
                parameter_form=BooleanChoice(
                    title=Title("Discover a service per COS"),
                    prefill=DefaultValue(True),
                ),
                required=False,
            ),
            "cos_include": _pattern_list(
                "COS to include",
                "Only classes of service matching one of these patterns are "
                "discovered. Empty: all COS.",
            ),
            "cos_exclude": _pattern_list(
                "COS to exclude",
                "Classes of service matching one of these patterns are not "
                "discovered, even if they match an include pattern.",
            ),
        }
    )


rule_spec_oposs_zimbra_licences_discovery = DiscoveryParameters(
    name="oposs_zimbra_licences_discovery",
    title=Title("Zimbra Licences discovery"),
    topic=Topic.APPLICATIONS,
    parameter_form=_discovery_form,
)

rule_spec_oposs_zimbra_licences_summary = CheckParameters(
    name="oposs_zimbra_licences_summary",
    title=Title("Zimbra Licences Summary"),
    topic=Topic.APPLICATIONS,
    condition=HostCondition(),
    parameter_form=_summary_form,
)

rule_spec_oposs_zimbra_licences_domain = CheckParameters(
    name="oposs_zimbra_licences_domain",
    title=Title("Zimbra Licences per domain"),
    topic=Topic.APPLICATIONS,
    condition=HostAndItemCondition(item_title=Title("Domain")),
    parameter_form=_domain_form,
)

rule_spec_oposs_zimbra_licences_cos = CheckParameters(
    name="oposs_zimbra_licences_cos",
    title=Title("Zimbra Licences per COS"),
    topic=Topic.APPLICATIONS,
    condition=HostAndItemCondition(item_title=Title("COS")),
    parameter_form=_cos_form,
)
