"""The rulesets agree with the check plugins' names and default parameters."""

from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    Integer,
    LevelDirection,
    LevelsType,
    List,
    MultipleChoice,
    RegularExpression,
    SimpleLevels,
    TimeSpan,
)
from cmk.rulesets.v1.rule_specs import (
    CheckParameters,
    DiscoveryParameters,
    HostAndItemCondition,
    HostCondition,
    Topic,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based import (
    oposs_zimbra_licences as plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    FEATURE_SHORT_NAMES,
)
from cmk_addons.plugins.oposs_zimbra_licences.rulesets import (
    oposs_zimbra_licences as rulesets,
)

CHECKS = {
    "summary": plugin.check_plugin_oposs_zimbra_licences_summary,
    "domain": plugin.check_plugin_oposs_zimbra_licences_domain,
    "cos": plugin.check_plugin_oposs_zimbra_licences_cos,
}


def rule_specs():
    return {
        value.name: value
        for name, value in vars(rulesets).items()
        if name.startswith("rule_spec_")
    }


def test_ruleset_names_match_check_plugins():
    specs = rule_specs()
    assert set(specs) == {
        "oposs_zimbra_licences_discovery",
        "oposs_zimbra_licences_summary",
        "oposs_zimbra_licences_domain",
        "oposs_zimbra_licences_cos",
    }
    for check in CHECKS.values():
        assert isinstance(specs[check.check_ruleset_name], CheckParameters)
    discovery = specs[plugin.check_plugin_oposs_zimbra_licences_domain.discovery_ruleset_name]
    assert isinstance(discovery, DiscoveryParameters)
    assert discovery.topic is Topic.APPLICATIONS
    assert isinstance(specs["oposs_zimbra_licences_summary"].condition, HostCondition)
    for key, title in (("domain", "Domain"), ("cos", "COS")):
        condition = specs["oposs_zimbra_licences_" + key].condition
        assert isinstance(condition, HostAndItemCondition)
        assert condition.item_title.localize(lambda s: s) == title


def test_ruleset_keys_cover_check_defaults():
    for key, check in CHECKS.items():
        spec = rule_specs()["oposs_zimbra_licences_" + key]
        elements = spec.parameter_form().elements
        assert set(check.check_default_parameters) <= set(elements)
        assert not any(e.required for e in elements.values())
    discovery = rule_specs()["oposs_zimbra_licences_discovery"].parameter_form().elements
    assert set(plugin.DISCOVERY_DEFAULTS) == set(discovery)
    assert not any(e.required for e in discovery.values())


def test_feature_choices_cover_short_names():
    elements = rule_specs()["oposs_zimbra_licences_summary"].parameter_form().elements
    form = elements["features"].parameter_form
    assert isinstance(form, MultipleChoice)
    assert [e.name for e in form.elements] == list(FEATURE_SHORT_NAMES.values())
    assert "features" in rule_specs()["oposs_zimbra_licences_domain"].parameter_form().elements
    assert "features" not in rule_specs()["oposs_zimbra_licences_cos"].parameter_form().elements


def test_defaults_validate_against_forms():
    for key, check in CHECKS.items():
        elements = rule_specs()["oposs_zimbra_licences_" + key].parameter_form().elements
        defaults = check.check_default_parameters

        age = elements["data_age"].parameter_form
        assert isinstance(age, SimpleLevels)
        assert age.level_direction is LevelDirection.UPPER
        assert isinstance(age.form_spec_template, TimeSpan)
        assert ("fixed", age.prefill_fixed_levels.value) == defaults["data_age"]

        for name in ("levels_be", "levels_pe", "levels_se", "levels_total"):
            form = elements[name].parameter_form
            assert isinstance(form, SimpleLevels)
            assert form.level_direction is LevelDirection.UPPER
            assert isinstance(form.form_spec_template, Integer)
            assert form.prefill_levels_type.value is LevelsType.NONE
            assert defaults[name] == ("no_levels", None)


def test_discovery_forms_match_defaults():
    elements = rule_specs()["oposs_zimbra_licences_discovery"].parameter_form().elements
    for key in ("domains", "cos"):
        form = elements[key].parameter_form
        assert isinstance(form, BooleanChoice)
        assert form.prefill.value is plugin.DISCOVERY_DEFAULTS[key]
    for key in ("domain_include", "domain_exclude", "cos_include", "cos_exclude"):
        form = elements[key].parameter_form
        assert isinstance(form, List)
        assert isinstance(form.element_template, RegularExpression)
        assert plugin.DISCOVERY_DEFAULTS[key] == []

