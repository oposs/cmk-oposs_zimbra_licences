import json
import time

import pytest
from cmk.agent_based.v2 import Metric, Result, State
from cmk_addons.plugins.oposs_zimbra_licences.agent_based import (
    oposs_zimbra_licences as agent_based,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    check_plugin_oposs_zimbra_licences_summary as plugin,
)
from cmk_addons.plugins.oposs_zimbra_licences.agent_based.oposs_zimbra_licences import (
    discover_oposs_zimbra_licences_summary,
)
from cmk_addons.plugins.oposs_zimbra_licences.lib.domain_metrics import load_domains
from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import parse_section

MTIME = 1797550200  # 2026-12-17 23:30 UTC
HOUR = 3600
DEFAULTS = plugin.check_default_parameters


@pytest.fixture(autouse=True)
def utc(monkeypatch):
    monkeypatch.delenv("OMD_ROOT", raising=False)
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
    assert results(items)[0].summary == (
        "Business Email Edition 2, Professional Edition 1, Standard Edition 0, total 3, "
        "Outlook (EWS) 2 (data from 2026-12-17 23:30)")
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
    assert results(items)[0].summary.startswith(
        "Business Email Edition 0, Professional Edition 0, Standard Edition 0, total 0")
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


def test_unknown_class_shows_its_code_and_keeps_the_state():
    items = run(section(rows=[["a", "BE", "c", "0"], ["a", "XE", "c", "0"], ["a", "", "c", "0"]]))
    assert results(items)[0].summary == (
        "Business Email Edition 1, Professional Edition 0, Standard Edition 0, "
        "(no class) 1, XE 1, total 3, Outlook (EWS) 0 (data from 2026-12-17 23:30)")
    assert all(r.state == State.OK for r in results(items))
    assert not [n for n in metrics(items) if "other" in n or "xe" in n]


def test_summary_details():
    items = run(section(account_level_data=None))
    text = " ".join(r.details for r in results(items))
    assert "account.level.data not found in zurt.properties" in text
    assert "ZURT version 1.0, file m.csv" in text


def test_summary_levels_on_total():
    items = run(section(), levels_total=("fixed", (2, 5)))
    assert any(r.state == State.WARN for r in results(items))
    assert results(items)[0].state == State.OK


def test_one_service_only():
    plugins = [v for n, v in vars(agent_based).items() if n.startswith("check_plugin_")]
    assert [p.service_name for p in plugins] == ["Zimbra Licenses"]


D = "oposs_zimbra_licences_domain_"


def test_domain_counts_in_details_and_metrics():
    items = run(section())
    details = [r.details for r in results(items)]
    assert "a.example: Business Email Edition 2, total 2, Outlook (EWS) 1" in details
    assert "b.example: Professional Edition 1, total 1, Outlook (EWS) 1" in details
    got = {n: v for n, v in metrics(items).items() if n.startswith(D)}
    assert got == {
        D + "a.example_be": 2, D + "a.example_bep": 0, D + "a.example_pe": 0, D + "a.example_se": 0,
        D + "a.example_ews": 1, D + "b.example_ews": 1,
        D + "b.example_be": 0, D + "b.example_bep": 0, D + "b.example_pe": 1, D + "b.example_se": 0,
    }


def test_domain_line_shows_an_unknown_class():
    items = run(section(rows=[["a.example", "BE", "c", "0"], ["a.example", "XE", "c", "0"]]))
    assert "a.example: Business Email Edition 1, XE 1, total 2" in [
        r.details for r in results(items)]


def test_no_feature_metrics():
    assert not [n for n in metrics(run(section())) if "feature" in n]


def test_stale_data_keeps_domain_text_without_metrics():
    items = run(section(age=50 * HOUR))
    assert any(r.details.startswith("a.example: ") for r in results(items))
    assert not [n for n in metrics(items) if n.startswith(D)]


def test_check_remembers_the_domains(monkeypatch, tmp_path):
    monkeypatch.setenv("OMD_ROOT", str(tmp_path))
    run(section())
    assert load_domains() == ["a.example", "b.example"]


def test_check_survives_an_unwritable_store(monkeypatch, tmp_path):
    (tmp_path / "var").write_text("not a directory")
    monkeypatch.setenv("OMD_ROOT", str(tmp_path))
    items = run(section())
    assert metrics(items)["oposs_zimbra_licences_total"] == 3
    assert any("Cannot store the domains" in r.details for r in results(items))
    assert all(r.state == State.OK for r in results(items))


def test_ews_is_counted_but_not_added_to_the_total():
    got = metrics(run(section()))
    assert got["oposs_zimbra_licences_ews"] == 2
    assert got["oposs_zimbra_licences_total"] == 3


def test_without_the_ews_column_nothing_is_claimed():
    items = run(section(features=["zimbraFeatureVoiceEnabled"]))
    assert "EWS" not in " ".join(r.summary + r.details for r in results(items))
    assert not [n for n in metrics(items) if n.endswith("ews")]


def test_unknown_or_missing_ews_flag_does_not_count():
    items = run(section(rows=[["a.example", "PE", "c", "?"], ["a.example", "PE", "c", ""]]))
    assert metrics(items)["oposs_zimbra_licences_ews"] == 0


def test_business_email_edition_plus_is_a_class_of_its_own():
    items = run(section(rows=[["a.example", "BEP", "c", "0"], ["a.example", "BE", "c", "0"]]))
    assert results(items)[0].summary.startswith(
        "Business Email Edition 1, Business Email Edition Plus 1, Professional Edition 0, ")
    assert metrics(items)["oposs_zimbra_licences_bep"] == 1
    assert metrics(items)[D + "a.example_bep"] == 1
    assert all(r.state == State.OK for r in results(items))
