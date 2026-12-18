"""The graphing definitions agree with the metrics the check yields."""

import importlib
import json

import pytest
from cmk.agent_based.v2 import Metric
from cmk.graphing.v1 import graphs, metrics, perfometers
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_summary as plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.graphing import (
    oposs_zimbra_licences as graphing_module,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import parse_section

PREFIX = "oposs_zimbra_licences_"
MTIME = 1797550200
KINDS = (("metric_", metrics.Metric), ("graph_", graphs.Graph),
         ("perfometer_", perfometers.Perfometer))


@pytest.fixture
def checked(monkeypatch, tmp_path):
    """Run the check on a site, then load the graphing module as a restart does."""
    monkeypatch.setenv("OMD_ROOT", str(tmp_path))
    rows = [["a.example", c, "c1", "1"] for c in ("BE", "BEP", "PE", "SE", "XX")]
    rows.append(["b.example", "BE", "c1", "1"])
    section = parse_section([[json.dumps({
        "format": 1, "file": "m.csv", "file_mtime": MTIME, "now": MTIME + 3600,
        "account_level_data": True, "zurt_version": "1.0", "features": ["zimbraFeatureEwsEnabled"],
        "rows": rows, "skipped_rows": 0, "error": None,
    })]])
    entries = list(plugin.check_function(params=plugin.check_default_parameters, section=section))
    names = {e.name for e in entries if isinstance(e, Metric)}
    return names, load_graphing()


def load_graphing():
    """The module's definitions, freshly evaluated."""
    spec = importlib.util.spec_from_file_location("graphing_fresh", graphing_module.__file__)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def defined(module, prefix, kind):
    return {n: v for n, v in vars(module).items()
            if n.startswith(prefix) and isinstance(v, kind)}


def test_every_yielded_metric_is_defined(checked):
    names, module = checked
    assert PREFIX + "domain_a.example_ews" in names
    assert names <= {m.name for m in defined(module, "metric_", metrics.Metric).values()}


def test_one_graph_for_the_total_and_one_per_domain(checked):
    _names, module = checked
    found = defined(module, "graph_", graphs.Graph).values()
    assert {g.name: g.title.localize(lambda s: s) for g in found} == {
        PREFIX + "classes": "Zimbra accounts per licence class",
        PREFIX + "domain_a.example": "a.example",
        PREFIX + "domain_b.example": "b.example",
    }


def test_graphs_stack_exactly_the_classes(checked):
    _names, module = checked
    for graph in defined(module, "graph_", graphs.Graph).values():
        base = PREFIX if graph.name == PREFIX + "classes" else graph.name + "_"
        assert list(graph.compound_lines) == [base + c for c in ("be", "bep", "pe", "se")]
        assert list(graph.optional) == [base + "ews"]
        # On top of an edition, so it must not be part of the stack.
        assert base + "ews" in graph.simple_lines


def test_domain_graph_is_complete_without_other_accounts(checked):
    names, module = checked
    graph = defined(module, "graph_", graphs.Graph)["graph_" + PREFIX + "domain_b.example"]
    assert set(graph.compound_lines) - set(graph.optional) <= names


def test_classes_have_the_same_colour_in_every_graph(checked):
    _names, module = checked
    colours = {m.name: m.color for m in defined(module, "metric_", metrics.Metric).values()}
    for c in ("be", "bep", "pe", "se", "ews"):
        assert colours[PREFIX + "domain_a.example_" + c] is colours[PREFIX + c]
    assert len({colours[PREFIX + c] for c in ("be", "bep", "pe", "se", "ews", "total")}) == 6


def test_names_are_prefixed_unique_and_match_the_variables(checked):
    _names, module = checked
    names = []
    for prefix, kind in KINDS:
        found = defined(module, prefix, kind)
        assert found
        for var, obj in found.items():
            assert obj.name.startswith(PREFIX)
            assert var == prefix + obj.name
            names.append(obj.name)
    # Metrics, graphs and perfometers share one site-wide name registry.
    assert len(names) == len(set(names))


def test_loads_without_a_domain_list(monkeypatch, tmp_path):
    monkeypatch.setenv("OMD_ROOT", str(tmp_path))
    assert list(defined(load_graphing(), "graph_", graphs.Graph)) == ["graph_" + PREFIX + "classes"]


def test_perfometer_divides_the_total_into_the_classes(checked):
    names, module = checked
    perf = module.perfometer_oposs_zimbra_licences_total_perfometer
    assert list(perf.segments) == [PREFIX + c for c in ("be", "bep", "pe", "se")]
    assert perf.focus_range.upper.value == PREFIX + "total"
    # Checkmk shows no bar if one of its metrics is missing.
    assert {*perf.segments, perf.focus_range.upper.value} <= names


def test_classes_are_spelled_out_in_every_legend(checked):
    _names, module = checked
    titles = {m.name: m.title.localize(lambda s: s)
              for m in defined(module, "metric_", metrics.Metric).values()}
    for base in (PREFIX, PREFIX + "domain_a.example_"):
        assert [titles[base + c] for c in ("be", "bep", "pe", "se", "ews")] == [
            "Business Email Edition", "Business Email Edition Plus",
            "Professional Edition", "Standard Edition",
            "Outlook (EWS)"]


def test_there_is_no_other_class(checked):
    names, module = checked
    defined_names = {m.name for m in defined(module, "metric_", metrics.Metric).values()}
    assert not [n for n in names | defined_names if n.endswith("_other")]
