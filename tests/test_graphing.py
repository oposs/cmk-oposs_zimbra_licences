"""The graphing definitions agree with the metrics the checks yield."""

import json
import time

import pytest
from cmk.agent_based.v2 import Metric
from cmk.graphing.v1 import graphs, metrics, perfometers
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_cos as cos_plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_domain as dom_plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_summary as sum_plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.graphing import (
    oposs_zimbra_licences as graphing,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    FEATURE_SHORT_NAMES,
    parse_section,
)

PREFIX = "oposs_zimbra_licences_"
MTIME = 1797550200


@pytest.fixture(autouse=True)
def utc(monkeypatch):
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def defined(prefix, kind):
    return {n: v for n, v in vars(graphing).items()
            if n.startswith(prefix) and isinstance(v, kind)}


def yielded_metric_names():
    """Every metric the three checks yield, features switched on."""
    features = sorted(FEATURE_SHORT_NAMES)
    rows = [["a.example", "BE", "c1", "1"], ["a.example", "PE", "c1", "1"],
            ["a.example", "SE", "c1", "1"], ["a.example", "XX", "c1", "1"]]
    data = {
        "format": 1, "file": "m.csv", "file_mtime": MTIME, "now": MTIME + 3600,
        "account_level_data": True, "zurt_version": "1.0",
        "features": features, "rows": rows, "skipped_rows": 0, "error": None,
    }
    sec = parse_section([[json.dumps(data)]])
    shorts = sorted(set(FEATURE_SHORT_NAMES.values()))
    names = set()
    for plugin, item in ((sum_plugin, None), (dom_plugin, "a.example"), (cos_plugin, "c1")):
        params = dict(plugin.check_default_parameters)
        params["features"] = shorts
        kwargs = {} if item is None else {"item": item}
        for entry in plugin.check_function(params=params, section=sec, **kwargs):
            if isinstance(entry, Metric):
                names.add(entry.name)
    return names


def test_every_yielded_metric_is_defined():
    got = yielded_metric_names()
    assert PREFIX + "other" in got and PREFIX + "data_age" in got
    assert PREFIX + "feature_ews" in got
    assert got <= {m.name for m in defined("metric_", metrics.Metric).values()}


def test_every_defined_metric_is_yielded_or_a_feature():
    names = {m.name for m in defined("metric_", metrics.Metric).values()}
    assert names == yielded_metric_names() | {
        PREFIX + "feature_" + s for s in FEATURE_SHORT_NAMES.values()}


def test_names_prefixed_and_variables_match():
    for prefix, kind in (("metric_", metrics.Metric), ("graph_", graphs.Graph),
                         ("perfometer_", perfometers.Perfometer)):
        found = defined(prefix, kind)
        assert found
        for var, obj in found.items():
            assert obj.name.startswith(PREFIX)
            assert var == prefix + obj.name


def test_class_graph_stacks_exactly_the_classes():
    graph = graphing.graph_oposs_zimbra_licences_classes
    assert list(graph.compound_lines) == [PREFIX + c for c in ("be", "pe", "se", "other")]
    assert list(graph.simple_lines) == [PREFIX + "total"]
    assert set(graph.optional) <= set(graph.compound_lines)


def test_class_colours_are_distinct():
    colours = [defined("metric_", metrics.Metric)["metric_" + PREFIX + c].color
               for c in ("be", "pe", "se", "other", "total")]
    assert len(set(colours)) == 5


def test_counts_are_unitless_integers():
    m = graphing.metric_oposs_zimbra_licences_be
    assert m.unit.notation.symbol == ""
    assert m.unit.precision.digits == 0


def test_perfometer_on_total():
    perf = graphing.perfometer_oposs_zimbra_licences_total_perfometer
    assert list(perf.segments) == [PREFIX + "total"]
    assert perf.focus_range.lower.value == 0
    assert isinstance(perf.focus_range.upper, perfometers.Open)


def test_names_do_not_collide():
    # Metrics, graphs and perfometers share one site-wide name registry.
    names = [o.name for kind, pre in ((metrics.Metric, "metric_"), (graphs.Graph, "graph_"),
                                      (perfometers.Perfometer, "perfometer_"))
             for o in defined(pre, kind).values()]
    assert len(names) == len(set(names))
