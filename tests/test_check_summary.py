import json
import time

import pytest
from cmk.agent_based.v2 import Metric, Result, State
from cmk_addons.plugins.oposs_zimbra_licences.agent_based import (
    oposs_zimbra_licences as agent_based,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_domain as dom_plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_summary as plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    discover_oposs_zimbra_licences_summary,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import parse_section

MTIME = 1797550200  # 2026-12-17 23:30 UTC
HOUR = 3600
DEFAULTS = plugin.check_default_parameters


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
        "rows": rows if rows is not None else [
            ["a.example", "BE", "c1", "1"], ["a.example", "BE", "c1", "0"],
            ["b.example", "PE", "c2", "1"],
        ],
        "skipped_rows": 0, "error": None,
    }
    data.update(over)
    return parse_section([[json.dumps(data)]])


def run(sec, **params):
    p = dict(DEFAULTS)
    p.update(params)
    return list(plugin.check_function(params=p, section=sec))


def results(items):
    return [i for i in items if isinstance(i, Result)]


def metrics(items):
    return {i.name: i.value for i in items if isinstance(i, Metric)}


def test_summary_ok_counts_and_text():
    items = run(section())
    assert results(items)[0].summary == "BE 2, PE 1, SE 0, total 3 (data from 2026-12-17 23:30)"
    m = metrics(items)
    assert m["oposs_zimbra_licences_be"] == 2
    assert m["oposs_zimbra_licences_total"] == 3
    assert "oposs_zimbra_licences_data_age" in m
    assert all(r.state == State.OK for r in results(items))


def test_discovery():
    assert len(list(discover_oposs_zimbra_licences_summary(section()))) == 1
    assert list(discover_oposs_zimbra_licences_summary(None)) == []


def test_summary_header_only_is_ok_with_zero():
    items = run(section(rows=[]))
    assert results(items)[0].summary.startswith("BE 0, PE 0, SE 0, total 0")
    assert metrics(items)["oposs_zimbra_licences_total"] == 0


def test_summary_stale_warn_and_crit():
    warn = run(section(age=30 * HOUR))
    assert any(r.state == State.WARN for r in results(warn))
    assert "oposs_zimbra_licences_be" in metrics(warn)
    crit = run(section(age=50 * HOUR))
    assert any(r.state == State.CRIT for r in results(crit))
    assert "oposs_zimbra_licences_be" not in metrics(crit)
    assert "oposs_zimbra_licences_total" not in metrics(crit)


def test_summary_future_mtime_age_zero():
    assert metrics(run(section(age=-5 * HOUR)))["oposs_zimbra_licences_data_age"] == 0


def test_summary_export_off_is_crit():
    items = run(section(account_level_data=False))
    assert results(items)[0] == Result(
        state=State.CRIT,
        summary="ZURT CSV export is switched off (account.level.data=false in zurt.properties)",
    )
    assert "oposs_zimbra_licences_be" not in metrics(items)


def test_summary_error_is_crit_only():
    items = run(section(error="cannot read file"))
    assert items == [Result(state=State.CRIT, summary="cannot read file")]


def test_summary_skipped_rows_warn():
    items = run(section(skipped_rows=2))
    warn = Result(
        state=State.WARN,
        summary="2 rows of m.csv could not be read, counts may be incomplete",
    )
    assert results(items).count(warn) == 1


def test_summary_other_class_summary_text_and_warn():
    items = run(section(rows=[["a", "BE", "c", "0"], ["a", "XE", "c", "0"], ["a", "", "c", "0"]]))
    assert results(items)[0].summary == (
        "BE 1, PE 0, SE 0, other 2, total 3 (data from 2026-12-17 23:30)")
    assert Result(
        state=State.WARN,
        summary="2 accounts without a known licence class: (empty), XE",
    ) in results(items)
    assert any(r.details == "Other classes: (empty), XE" for r in results(items))


def test_summary_without_other_has_no_other_text():
    assert "other" not in results(run(section()))[0].summary


def test_summary_other_classes_and_unknown_flag():
    items = run(section(rows=[["a", "XX", "c", "0"]], account_level_data=None))
    text = " ".join(r.details for r in results(items))
    assert "XX" in text
    assert "account.level.data not found in zurt.properties" in text
    assert "ZURT version 1.0, file m.csv" in text
    assert metrics(items)["oposs_zimbra_licences_other"] == 1


def test_summary_levels_on_total():
    items = run(section(), levels_total=("fixed", (2, 5)))
    assert any(r.state == State.WARN for r in results(items))
    assert results(items)[0].state == State.OK


def test_summary_features_selected_only():
    items = run(section(), features=["ews"])
    names = [n for n in metrics(items) if "feature_" in n]
    assert names == ["oposs_zimbra_licences_feature_ews"]
    assert metrics(items)["oposs_zimbra_licences_feature_ews"] == 2
    assert not [n for n in metrics(run(section(), features=[])) if "feature_" in n]


def test_service_names():
    assert plugin.service_name == "Zimbra Licenses"
    assert dom_plugin.service_name == "Zimbra Licences %s"


def test_no_cos_service():
    assert not [name for name in vars(agent_based) if name.endswith("_cos")]
