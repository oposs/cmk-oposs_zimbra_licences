"""Metrics, the stacked licence-class graph and the perfometer.

Checkmk picks the definitions up by their module-level names (metric_*,
graph_*, perfometer_*), so the per-feature metrics are bound with globals().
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
from cmk.graphing.v1.perfometers import Closed, FocusRange, Open, Perfometer
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    FEATURE_SHORT_NAMES,
)

PREFIX = "oposs_zimbra_licences_"

# Counts are plain integers without a unit symbol.
_COUNT = Unit(DecimalNotation(""), StrictPrecision(0))

metric_oposs_zimbra_licences_be = Metric(
    name=PREFIX + "be", title=Title("BE licences"), unit=_COUNT, color=Color.BLUE)
metric_oposs_zimbra_licences_pe = Metric(
    name=PREFIX + "pe", title=Title("PE licences"), unit=_COUNT, color=Color.GREEN)
metric_oposs_zimbra_licences_se = Metric(
    name=PREFIX + "se", title=Title("SE licences"), unit=_COUNT, color=Color.ORANGE)
metric_oposs_zimbra_licences_other = Metric(
    name=PREFIX + "other", title=Title("Other licence classes"), unit=_COUNT,
    color=Color.PURPLE)
metric_oposs_zimbra_licences_total = Metric(
    name=PREFIX + "total", title=Title("Total accounts"), unit=_COUNT,
    color=Color.DARK_GRAY)

metric_oposs_zimbra_licences_data_age = Metric(
    name=PREFIX + "data_age", title=Title("Age of the ZURT data"),
    unit=Unit(TimeNotation()), color=Color.GRAY)

for _short in sorted(set(FEATURE_SHORT_NAMES.values())):
    globals()["metric_" + PREFIX + "feature_" + _short] = Metric(
        name=PREFIX + "feature_" + _short,
        title=Title("Accounts with feature %s") % _short,
        unit=_COUNT,
        color=Color.CYAN,
    )

graph_oposs_zimbra_licences_classes = Graph(
    name=PREFIX + "classes",
    title=Title("Zimbra accounts per licence class"),
    compound_lines=[PREFIX + "be", PREFIX + "pe", PREFIX + "se", PREFIX + "other"],
    simple_lines=[PREFIX + "total"],
    # "other" is only reported when such accounts exist.
    optional=[PREFIX + "other"],
)

perfometer_oposs_zimbra_licences_total_perfometer = Perfometer(
    name=PREFIX + "total_perfometer",
    focus_range=FocusRange(Closed(0), Open(100)),
    segments=[PREFIX + "total"],
)
