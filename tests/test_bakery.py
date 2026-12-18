"""The bakery plugin turns the agent rule into the agent plugin and its config."""

import json
from pathlib import Path

import pytest
from cmk.base.cee.plugins.bakery import oposs_zimbra_licences as bakery
from cmk.rulesets.v1.form_specs import BooleanChoice, String, TimeSpan, validators
from cmk.rulesets.v1.rule_specs import AgentConfig, Topic
from cmk_addons.plugins.oposs_zimbra_licences.rulesets import bakery as bakery_rules

from agent_plugin import load_agent


def bake(conf):
    artifacts = list(bakery.get_oposs_zimbra_licences_files(conf))
    plugins = [a for a in artifacts if "source" in a.kwargs]
    configs = [a for a in artifacts if "lines" in a.kwargs]
    assert len(plugins) + len(configs) == len(artifacts)
    return plugins, configs


def config_json(config):
    assert config.kwargs["target"] == Path("oposs_zimbra_licences.json")
    assert config.kwargs["include_header"] is False
    return json.loads("\n".join(config.kwargs["lines"]))


@pytest.mark.parametrize("conf", [None, {"deploy": False}])
def test_bakery_disabled_yields_nothing(conf):
    assert list(bakery.get_oposs_zimbra_licences_files(conf)) == []


def test_bakery_defaults():
    plugins, configs = bake({"deploy": True})
    assert len(plugins) == 1 and len(configs) == 1
    plugin = plugins[0].kwargs
    assert plugin["source"] == Path("oposs_zimbra_licences")
    assert plugin["interval"] == 3600
    assert plugin["base_os"] == bakery.OS.LINUX
    assert configs[0].kwargs["base_os"] == bakery.OS.LINUX
    assert config_json(configs[0]) == {
        "data_dir": "/opt/zurt/data", "zurt_conf_dir": "/opt/zurt/conf"}


def test_bakery_custom_paths():
    _, configs = bake({"deploy": True, "data_dir": "/srv/z/data", "zurt_conf_dir": "/srv/z/conf"})
    assert config_json(configs[0]) == {
        "data_dir": "/srv/z/data", "zurt_conf_dir": "/srv/z/conf"}


def test_bakery_interval_is_int():
    plugins, _ = bake({"deploy": True, "interval": 900.0})
    assert plugins[0].kwargs["interval"] == 900
    assert isinstance(plugins[0].kwargs["interval"], int)


def test_bakery_json_round_trips_through_agent_load_config(tmp_path):
    _, configs = bake({"deploy": True, "data_dir": "/srv/z/data", "zurt_conf_dir": "/srv/z/conf"})
    path = tmp_path / "oposs_zimbra_licences.json"
    path.write_text("\n".join(configs[0].kwargs["lines"]) + "\n")
    cfg = load_agent().load_config(str(path))
    assert cfg["data_dir"] == "/srv/z/data"
    assert cfg["zurt_conf_dir"] == "/srv/z/conf"


def test_bakery_ruleset_name_matches():
    spec = bakery_rules.rule_spec_oposs_zimbra_licences_bakery
    assert isinstance(spec, AgentConfig)
    assert spec.name == "oposs_zimbra_licences"
    assert spec.topic == Topic.APPLICATIONS


def test_bakery_ruleset_form():
    elements = bakery_rules.rule_spec_oposs_zimbra_licences_bakery.parameter_form().elements
    assert set(elements) == {"deploy", "interval", "data_dir", "zurt_conf_dir"}
    assert isinstance(elements["deploy"].parameter_form, BooleanChoice)
    assert elements["deploy"].required
    assert isinstance(elements["interval"].parameter_form, TimeSpan)
    assert isinstance(elements["data_dir"].parameter_form, String)
    assert isinstance(elements["zurt_conf_dir"].parameter_form, String)


@pytest.mark.parametrize("key", ["data_dir", "zurt_conf_dir"])
def test_bakery_path_validator_requires_absolute(key):
    form = bakery_rules.rule_spec_oposs_zimbra_licences_bakery.parameter_form().elements[key].parameter_form
    def check(value):
        for validate in form.custom_validate:
            validate(value)

    check("/opt/x")
    for bad in ("", "relative/path"):
        with pytest.raises(validators.ValidationError):
            check(bad)


def test_bakery_interval_minimum_300():
    form = bakery_rules.rule_spec_oposs_zimbra_licences_bakery.parameter_form().elements["interval"].parameter_form
    for validate in form.custom_validate:
        validate(300.0)
        with pytest.raises(validators.ValidationError):
            validate(299.0)


def test_bakery_interval_maximum_24_hours():
    form = bakery_rules.rule_spec_oposs_zimbra_licences_bakery.parameter_form().elements["interval"].parameter_form
    for validate in form.custom_validate:
        validate(86400.0)
        with pytest.raises(validators.ValidationError):
            validate(86401.0)


def test_bakery_interval_title_does_not_suggest_async_switch():
    form = bakery_rules.rule_spec_oposs_zimbra_licences_bakery.parameter_form().elements["interval"].parameter_form
    assert form.title.localize(lambda s: s) == "Interval"
