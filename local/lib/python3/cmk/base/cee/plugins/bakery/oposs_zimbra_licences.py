"""Agent bakery plugin: deploys the Zimbra licences agent plugin and its JSON config.

The rule is "Zimbra licences (Linux)" (rulesets/bakery.py of the
oposs_zimbra_licences plugin). The agent plugin reads
$MK_CONFDIR/oposs_zimbra_licences.json; keys left out fall back to its defaults.
"""

import json
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from cmk.base.plugins.bakery.bakery_api.v1 import (
    OS,
    Plugin,
    PluginConfig,
    register,
)

_DEFAULT_INTERVAL = 3600
_DEFAULT_DATA_DIR = "/opt/zurt/data"
_DEFAULT_ZURT_CONF_DIR = "/opt/zurt/conf"


def get_oposs_zimbra_licences_files(
    conf: Mapping[str, Any] | None,
) -> Iterator[Plugin | PluginConfig]:
    if conf is None or not conf.get("deploy", True):
        return
    yield Plugin(
        base_os=OS.LINUX,
        source=Path("oposs_zimbra_licences"),
        interval=int(conf.get("interval", _DEFAULT_INTERVAL)),
    )
    agent_config = {
        "data_dir": str(conf.get("data_dir", _DEFAULT_DATA_DIR)),
        "zurt_conf_dir": str(conf.get("zurt_conf_dir", _DEFAULT_ZURT_CONF_DIR)),
    }
    yield PluginConfig(
        base_os=OS.LINUX,
        lines=json.dumps(agent_config, indent=2).splitlines(),
        target=Path("oposs_zimbra_licences.json"),
        include_header=False,
    )


register.bakery_plugin(
    name="oposs_zimbra_licences",
    files_function=get_oposs_zimbra_licences_files,
)
