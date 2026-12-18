import json
import time

import pytest
from cmk.agent_based.v2 import Metric, Result, Service, State
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    DISCOVERY_DEFAULTS,
    discover_oposs_zimbra_licences_cos,
    discover_oposs_zimbra_licences_domain,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_cos as cos_plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_domain as dom_plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import parse_section

MTIME = 1797550200
HOUR = 3600
ROWS = [
    ["alpha.test", "BE", "c1", "1"], ["alpha.test", "BE", "c1", "0"],
    ["alpha.example", "PE", "c2", "1"],
    ["beta.example", "SE", "c2", "1"], ["beta.example", "BE", "c1", "0"],
]


@pytest.fixture(autouse=True)
def utc(monkeypatch):
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def section(rows=None, age=HOUR, **over):
    data = {
        "format": 1, "file": "m.csv", "file_mtime": MTIME, "now": MTIME + age,
        "account_level_data": True, "zurt_version": "1.0",
        "features": ["zimbraFeatureEwsEnabled"],
        "rows": ROWS if rows is None else rows,
        "skipped_rows": 0, "error": None,
    }
    data.update(over)
    return parse_section([[json.dumps(data)]])


def disc(fn, sec, **params):
    p = dict(DISCOVERY_DEFAULTS)
    p.update(params)
    return [s.item for s in fn(params=p, section=sec)]


def run(plugin, item, sec, **params):
    p = dict(plugin.check_default_parameters)
    p.update(params)
    return list(plugin.check_function(item=item, params=p, section=sec))


def results(items):
    return [i for i in items if isinstance(i, Result)]


def metrics(items):
    return {i.name: i.value for i in items if isinstance(i, Metric)}


def test_discovery_all_by_default():
    assert disc(discover_oposs_zimbra_licences_domain, section()) == [
        "alpha.example", "alpha.test", "beta.example"]
    assert disc(discover_oposs_zimbra_licences_cos, section()) == ["c1", "c2"]
    assert list(discover_oposs_zimbra_licences_domain(params=DISCOVERY_DEFAULTS, section=None)) == []
    assert isinstance(next(discover_oposs_zimbra_licences_cos(params=DISCOVERY_DEFAULTS, section=section())), Service)


def test_discovery_include_exclude_regex():
    got = disc(discover_oposs_zimbra_licences_domain, section(),
               domain_include=["alpha"], domain_exclude=["alpha\\.test"])
    assert got == ["alpha.example"]
    assert disc(discover_oposs_zimbra_licences_cos, section(), cos_exclude=["c1"]) == ["c2"]


def test_discovery_switched_off():
    assert disc(discover_oposs_zimbra_licences_domain, section(), domains=False) == []
    assert disc(discover_oposs_zimbra_licences_cos, section(), domains=False) == ["c1", "c2"]
    assert disc(discover_oposs_zimbra_licences_cos, section(), cos=False) == []


def test_domain_counts_and_stacked_metrics():
    items = run(dom_plugin, "alpha.test", section())
    assert results(items)[0].summary == "BE 2, PE 0, SE 0, total 2 (data from 2026-12-17 23:30)"
    m = metrics(items)
    assert (m["oposs_zimbra_licences_be"], m["oposs_zimbra_licences_pe"],
            m["oposs_zimbra_licences_se"], m["oposs_zimbra_licences_total"]) == (2, 0, 0, 2)


def test_domain_features_selected():
    m = metrics(run(dom_plugin, "alpha.test", section(), features=["ews"]))
    assert m["oposs_zimbra_licences_feature_ews"] == 1
    assert "oposs_zimbra_licences_feature_ews" not in metrics(run(dom_plugin, "alpha.test", section()))


def test_domain_vanished_is_crit():
    items = run(dom_plugin, "gone.test", section())
    assert results(items)[-1] == Result(state=State.CRIT, summary="domain not found in ZURT data")


def test_domain_vanished_with_empty_export_is_crit():
    items = run(dom_plugin, "alpha.test", section(rows=[]))
    assert results(items)[-1].summary == "domain not found in ZURT data"


def test_domain_on_source_error_reports_cause_not_vanished():
    items = run(dom_plugin, "alpha.test", section(rows=[], error="cannot read file"))
    assert items == [Result(state=State.CRIT, summary="cannot read file")]


def test_domain_export_off_is_crit_with_export_text():
    items = run(dom_plugin, "gone.test", section(account_level_data=False))
    assert items == [Result(
        state=State.CRIT,
        summary="ZURT CSV export is switched off (account.level.data=false in zurt.properties)")]


def test_domain_no_file_reports_cause():
    items = run(dom_plugin, "alpha.test", section(file_mtime=None))
    assert items == [Result(state=State.CRIT, summary="no data file")]


def test_domain_stale_past_crit_writes_no_count_metrics():
    items = run(dom_plugin, "alpha.test", section(age=50 * HOUR))
    assert any(r.state == State.CRIT for r in results(items))
    assert "oposs_zimbra_licences_be" not in metrics(items)
    assert "oposs_zimbra_licences_total" not in metrics(items)


def test_cos_with_two_classes_is_ok():
    items = run(cos_plugin, "c2", section())
    assert results(items)[0].summary == "BE 0, PE 1, SE 1, total 2 (data from 2026-12-17 23:30)"
    assert all(r.state == State.OK for r in results(items))
    assert metrics(items)["oposs_zimbra_licences_total"] == 2


def test_cos_vanished_is_crit():
    items = run(cos_plugin, "gone", section())
    assert results(items)[-1] == Result(state=State.CRIT, summary="COS not found in ZURT data")


def test_cos_on_source_error_reports_cause():
    items = run(cos_plugin, "c1", section(error="boom"))
    assert items == [Result(state=State.CRIT, summary="boom")]


OTHER_ROWS = [
    ["x.example", "BE", "c1", "0"],
    ["x.example", "XE", "c1", "0"],
    ["x.example", "", "c1", "0"],
]
OTHER_TEXT = "Other classes: (empty), XE"
OTHER_WARN = "2 accounts without a known licence class: (empty), XE"


def test_domain_other_class_in_summary_notice_and_warn():
    items = run(dom_plugin, "x.example", section(rows=OTHER_ROWS))
    assert results(items)[0].summary == (
        "BE 1, PE 0, SE 0, other 2, total 3 (data from 2026-12-17 23:30)")
    assert Result(state=State.WARN, summary=OTHER_WARN) in results(items)
    assert any(r.details == OTHER_TEXT for r in results(items))


def test_cos_other_class_in_summary_and_notice_without_warn():
    items = run(cos_plugin, "c1", section(rows=OTHER_ROWS))
    assert results(items)[0].summary == (
        "BE 1, PE 0, SE 0, other 2, total 3 (data from 2026-12-17 23:30)")
    assert any(r.details == OTHER_TEXT for r in results(items))
    assert all(r.state == State.OK for r in results(items))


def test_domain_and_cos_without_other_keep_text():
    for plugin, item in ((dom_plugin, "alpha.test"), (cos_plugin, "c1")):
        items = run(plugin, item, section())
        assert "other" not in results(items)[0].summary
        assert not any("Other classes" in r.details for r in results(items))


@pytest.mark.parametrize("plugin,item", [(dom_plugin, "alpha.test"), (cos_plugin, "c1")])
def test_domain_and_cos_warn_on_skipped_rows(plugin, item):
    items = run(plugin, item, section(skipped_rows=3))
    assert Result(
        state=State.WARN,
        summary="3 rows of m.csv could not be read, counts may be incomplete",
    ) in results(items)


def test_discovery_ignores_invalid_regex():
    assert disc(discover_oposs_zimbra_licences_domain, section(),
                domain_include=["(", "alpha\\.test"]) == ["alpha.test"]
    assert disc(discover_oposs_zimbra_licences_domain, section(),
                domain_exclude=["("]) == ["alpha.example", "alpha.test", "beta.example"]
