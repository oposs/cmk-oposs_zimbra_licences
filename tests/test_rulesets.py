"""The ruleset agrees with the check plugin's name and default parameters."""

from cmk.rulesets.v1.form_specs import (
    Integer,
    LevelDirection,
    LevelsType,
    SimpleLevels,
    TimeSpan,
)
from cmk.rulesets.v1.rule_specs import CheckParameters, HostCondition
from cmk_addons.plugins.oposs_zimbra_licences.agent_based import (
    oposs_zimbra_licences as plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.rulesets import (
    oposs_zimbra_licences as rulesets,
)

CHECK = plugin.check_plugin_oposs_zimbra_licences_summary
SPEC = rulesets.rule_spec_oposs_zimbra_licences_summary


def test_only_ruleset_belongs_to_the_check():
    assert [n for n in vars(rulesets) if n.startswith("rule_spec_")] == [
        "rule_spec_oposs_zimbra_licences_summary"]
    assert isinstance(SPEC, CheckParameters)
    assert SPEC.name == CHECK.check_ruleset_name
    assert isinstance(SPEC.condition, HostCondition)


def test_form_covers_the_defaults_and_ignores_old_features():
    form = SPEC.parameter_form()
    assert set(form.elements) == set(CHECK.check_default_parameters)
    assert not any(e.required for e in form.elements.values())
    assert tuple(form.ignored_elements) == ("features",)


def test_defaults_validate_against_the_form():
    elements = SPEC.parameter_form().elements
    defaults = CHECK.check_default_parameters
    age = elements["data_age"].parameter_form
    assert isinstance(age, SimpleLevels)
    assert age.level_direction is LevelDirection.UPPER
    assert isinstance(age.form_spec_template, TimeSpan)
    assert ("fixed", age.prefill_fixed_levels.value) == defaults["data_age"]
    for name in ("levels_be", "levels_bep", "levels_pe", "levels_se", "levels_total"):
        form = elements[name].parameter_form
        assert isinstance(form, SimpleLevels)
        assert form.level_direction is LevelDirection.UPPER
        assert isinstance(form.form_spec_template, Integer)
        assert form.prefill_levels_type.value is LevelsType.NONE
        assert defaults[name] == ("no_levels", None)
