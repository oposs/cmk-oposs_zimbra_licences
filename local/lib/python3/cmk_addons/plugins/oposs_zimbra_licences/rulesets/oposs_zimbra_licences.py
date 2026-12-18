"""Ruleset of the Zimbra licence check."""

from typing import Any

from cmk.rulesets.v1 import Help, Title
from cmk.rulesets.v1.form_specs import (
    DefaultValue,
    DictElement,
    Dictionary,
    Integer,
    LevelDirection,
    LevelsType,
    SimpleLevels,
    TimeMagnitude,
    TimeSpan,
)
from cmk.rulesets.v1.rule_specs import (
    CheckParameters,
    HostCondition,
    Topic,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_checks import DATA_AGE_DEFAULT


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


def _count_elements() -> dict[str, DictElement[Any]]:
    return {
        "data_age": _data_age(),
        "levels_be": _count_levels("Business Email Edition (BE)"),
        "levels_bep": _count_levels("Business Email Edition Plus (BEP)"),
        "levels_pe": _count_levels("Professional Edition (PE)"),
        "levels_se": _count_levels("Standard Edition (SE)"),
        "levels_total": _count_levels("all"),
    }


def _summary_form() -> Dictionary:
    return Dictionary(
        elements=_count_elements(),
        # Rules saved before 0.3.0 may still hold the feature selection.
        ignored_elements=("features",),
    )


rule_spec_oposs_zimbra_licences_summary = CheckParameters(
    name="oposs_zimbra_licences_summary",
    title=Title("Zimbra Licenses"),
    topic=Topic.APPLICATIONS,
    condition=HostCondition(),
    parameter_form=_summary_form,
)
