"""Metrics, the stacked licence-class graphs and the perfometer.

Checkmk picks the definitions up by their module-level names (metric_*,
graph_*, perfometer_*), so those of the domains are bound with globals().
The domains come from the file the check keeps; a new domain gets its graph
when the web interface restarts.
"""

from cmk.graphing.v1 import Title
from cmk.graphing.v1.graphs import Graph
from cmk.graphing.v1.metrics import (
    Color,
    DecimalNotation,
    Metric,
    StrictPrecision,
    TimeNotation,
    Unit,
)
from cmk.graphing.v1.perfometers import Closed, FocusRange, Perfometer
from cmk_addons.plugins.oposs_zimbra_licences.lib.domain_metrics import (
    METRIC_PREFIX,
    domain_metric,
    domain_prefix,
    load_domains,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    CLASS_TITLES,
    EWS_TITLE,
)

# Counts are plain integers without a unit symbol.
_COUNT = Unit(DecimalNotation(""), StrictPrecision(0))

_CLASSES = {
    "be": (Title(CLASS_TITLES["be"]), Color.BLUE),
    "bep": (Title(CLASS_TITLES["bep"]), Color.CYAN),
    "pe": (Title(CLASS_TITLES["pe"]), Color.GREEN),
    "se": (Title(CLASS_TITLES["se"]), Color.ORANGE),
}
# Accounts with EWS are in a class already: a line, not a layer of the stack.
_COUNTS = {**_CLASSES, "ews": (Title(EWS_TITLE), Color.YELLOW)}


def _define(prefix, definition):
    globals()[prefix + definition.name] = definition


for _key, (_title, _color) in _COUNTS.items():
    _define("metric_", Metric(
        name=METRIC_PREFIX + _key, title=_title, unit=_COUNT, color=_color))

metric_oposs_zimbra_licences_total = Metric(
    name=METRIC_PREFIX + "total", title=Title("Total accounts"), unit=_COUNT,
    color=Color.DARK_GRAY)

metric_oposs_zimbra_licences_data_age = Metric(
    name=METRIC_PREFIX + "data_age", title=Title("Age of the ZURT data"),
    unit=Unit(TimeNotation()), color=Color.GRAY)

graph_oposs_zimbra_licences_classes = Graph(
    name=METRIC_PREFIX + "classes",
    title=Title("Zimbra accounts per licence class"),
    compound_lines=[METRIC_PREFIX + key for key in _CLASSES],
    simple_lines=[METRIC_PREFIX + "total", METRIC_PREFIX + "ews"],
    # Only reported when ZURT has the column.
    optional=[METRIC_PREFIX + "ews"],
)

for _domain in load_domains():
    for _key, (_title, _color) in _COUNTS.items():
        _define("metric_", Metric(
            name=domain_metric(_domain, _key), title=_title, unit=_COUNT, color=_color))
    _define("graph_", Graph(
        name=domain_prefix(_domain),
        title=Title("%s") % _domain,
        compound_lines=[domain_metric(_domain, key) for key in _CLASSES],
        simple_lines=[domain_metric(_domain, "ews")],
        optional=[domain_metric(_domain, "ews")],
    ))

perfometer_oposs_zimbra_licences_total_perfometer = Perfometer(
    name=METRIC_PREFIX + "total_perfometer",
    # The whole bar is the total, divided into the licence classes.
    focus_range=FocusRange(Closed(0), Closed(METRIC_PREFIX + "total")),
    segments=[METRIC_PREFIX + key for key in _CLASSES],
)
