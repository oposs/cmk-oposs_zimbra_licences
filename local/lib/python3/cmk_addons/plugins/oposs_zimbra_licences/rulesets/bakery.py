"""Agent bakery rule: deploy and configure the Zimbra licences agent plugin."""

from cmk.rulesets.v1 import Help, Label, Message, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    DefaultValue,
    DictElement,
    Dictionary,
    String,
    TimeMagnitude,
    TimeSpan,
    validators,
)
from cmk.rulesets.v1.rule_specs import AgentConfig, Topic


def _validate_absolute_path(value: str) -> None:
    if not value.startswith("/"):
        raise validators.ValidationError(Message("The path must be absolute and start with /."))


def _path_element(title: str, help_text: str, default: str) -> DictElement:
    return DictElement(
        parameter_form=String(
            title=Title(title),
            help_text=Help(help_text),
            prefill=DefaultValue(default),
            custom_validate=(
                validators.LengthInRange(min_value=1),
                _validate_absolute_path,
            ),
        ),
    )


def _parameter_form() -> Dictionary:
    return Dictionary(
        help_text=Help(
            "Deploys the agent plugin oposs_zimbra_licences, which reads the "
            "ZURT licence CSV export of a Zimbra server."
        ),
        elements={
            "deploy": DictElement(
                required=True,
                parameter_form=BooleanChoice(
                    title=Title("Deploy the Zimbra licences plugin"),
                    label=Label("Deploy"),
                    prefill=DefaultValue(True),
                ),
            ),
            "interval": DictElement(
                parameter_form=TimeSpan(
                    title=Title("Interval"),
                    help_text=Help(
                        "How often the plugin runs; the agent caches its output in between. "
                        "Default 1 hour."
                    ),
                    displayed_magnitudes=[TimeMagnitude.HOUR, TimeMagnitude.MINUTE],
                    prefill=DefaultValue(3600.0),
                    custom_validate=(
                        validators.NumberInRange(
                            min_value=300.0,
                            max_value=86400.0,
                            error_msg=Message(
                                "The interval must be between 5 minutes and 24 hours."
                            ),
                        ),
                    ),
                ),
            ),
            "data_dir": _path_element(
                "ZURT data directory",
                "Directory with the ZURT CSV export. Default /opt/zurt/data.",
                "/opt/zurt/data",
            ),
            "zurt_conf_dir": _path_element(
                "ZURT configuration directory",
                "Directory with zurt.properties. Default /opt/zurt/conf.",
                "/opt/zurt/conf",
            ),
        },
    )


rule_spec_oposs_zimbra_licences_bakery = AgentConfig(
    name="oposs_zimbra_licences",
    title=Title("Zimbra licences (Linux)"),
    topic=Topic.APPLICATIONS,
    parameter_form=_parameter_form,
)
