import ast
import json
import os
import types

import pytest
from agent_plugin import AGENT_PATH, load_agent

agent = load_agent()

HEADER = (
    "email, domain, cos, CustomerCOS, zimbraFeatureMAPIConnectorEnabled, "
    "zimbraFeatureMobileSyncEnabled, zimbraArchiveEnabled, "
    "zimbraFeatureConversationsEnabled, zimbraFeatureTaggingEnabled, "
    "zimbraFeatureAdvancedSearchEnabled, zimbraAttachmentsIndexingEnabled, "
    "zimbraFeatureViewInHtmlEnabled, zimbraFeatureGroupCalendarEnabled, "
    "zimbraFreebusyExchangeURL, zimbraFeatureSharingEnabled, "
    "zimbraFeatureTasksEnabled, zimbraFeatureBriefcasesEnabled, "
    "zimbraFeatureSMIMEEnabled, zimbraFeatureVoiceEnabled, "
    "zimbraFeatureManageZimlets, zimbraFeatureCalendarEnabled, "
    "zimbraFeatureEwsEnabled"
)
N_FEATURES = 18


def _row(email, domain, cos, ccos, flags=None):
    values = flags if flags is not None else ["false"] * N_FEATURES
    return ",".join([email, domain, cos, ccos] + values)


def _csv_text(rows=None, header=HEADER, newline="\n"):
    rows = rows if rows is not None else [
        _row("one@alpha.example", "alpha.example", "BE", "alpha-forward"),
        _row("two@beta.example", "beta.example", "PE", "default"),
    ]
    return newline.join([header] + rows) + newline


@pytest.fixture
def zurt(tmp_path):
    data = tmp_path / "data"
    conf = tmp_path / "conf"
    data.mkdir()
    conf.mkdir()
    csv_path = data / "mailboxes-20261218-03-00-01.csv"
    csv_path.write_text(_csv_text(), encoding="utf-8")
    (conf / "zurt.properties").write_text(
        "# comment\naccount.level.data=true\n", encoding="utf-8")
    (conf / ".version").write_text("1.0.10.1760530105\n", encoding="utf-8")
    return types.SimpleNamespace(
        data=str(data), conf=str(conf), csv=str(csv_path), csv_path=csv_path)


def test_agent_is_python38_syntax_and_executable():
    source = AGENT_PATH.read_text(encoding="utf-8")
    ast.parse(source, filename=str(AGENT_PATH), feature_version=(3, 8))
    assert source.startswith("#!/usr/bin/env python3\n")
    assert os.access(AGENT_PATH, os.X_OK)


def test_parse_csv_drops_email_and_maps_flags(zurt):
    features, rows, skipped = agent.parse_csv(zurt.csv)
    assert features[0] == "zimbraFeatureMAPIConnectorEnabled"
    assert len(features) == 18
    assert rows[0][:3] == ["alpha.example", "BE", "alpha-forward"]
    assert rows[0][3] == "0" * 18
    assert not any("@" in field for row in rows for field in row)
    assert skipped == 0


def test_parse_csv_crlf_and_bom(zurt):
    expected = agent.parse_csv(zurt.csv)
    zurt.csv_path.write_bytes(("\ufeff" + _csv_text(newline="\r\n")).encode("utf-8"))
    assert agent.parse_csv(zurt.csv) == expected


def test_parse_csv_skips_short_rows(zurt):
    zurt.csv_path.write_text(_csv_text([
        _row("one@alpha.example", "alpha.example", "BE", "alpha-forward"),
        "a@b.example,b.example,BE,default,true",
    ]), encoding="utf-8")
    _features, rows, skipped = agent.parse_csv(zurt.csv)
    assert len(rows) == 1
    assert skipped == 1


def test_parse_csv_finds_columns_by_name(zurt):
    header = HEADER.replace("email, domain, cos, CustomerCOS", "email, cos, CustomerCOS, domain")
    row = "one@alpha.example,BE,alpha-forward,alpha.example," + ",".join(["true"] * N_FEATURES)
    zurt.csv_path.write_text(_csv_text([row], header=header), encoding="utf-8")
    _features, rows, _skipped = agent.parse_csv(zurt.csv)
    assert rows == [["alpha.example", "BE", "alpha-forward", "1" * 18]]


def test_flag_other_value_is_question_mark(zurt):
    flags = ["true", "false", "https://x"] + ["false"] * (N_FEATURES - 3)
    zurt.csv_path.write_text(_csv_text([
        _row("one@alpha.example", "alpha.example", "BE", "alpha-forward", flags),
    ]), encoding="utf-8")
    _features, rows, _skipped = agent.parse_csv(zurt.csv)
    assert rows[0][3] == "10?" + "0" * (N_FEATURES - 3)


def test_newest_csv_by_mtime(tmp_path):
    newer = tmp_path / "mailboxes-20200101-00-00-00.csv"
    older = tmp_path / "mailboxes-20261231-00-00-00.csv"
    other = tmp_path / "notes.csv"
    for path in (newer, older, other):
        path.write_text("x", encoding="utf-8")
    os.utime(older, (1000, 1000))
    os.utime(newer, (2000, 2000))
    os.utime(other, (3000, 3000))
    assert agent.newest_csv(str(tmp_path)) == str(newer)


def test_newest_csv_skips_file_still_being_written(tmp_path):
    done = tmp_path / "mailboxes-20261217-03-00-01.csv"
    fresh = tmp_path / "mailboxes-20261218-03-00-01.csv"
    for path in (done, fresh):
        path.write_text("x", encoding="utf-8")
    os.utime(done, (1000, 1000))
    os.utime(fresh, (9950, 9950))
    assert agent.newest_csv(str(tmp_path), now=10000.0) == str(done)


def test_newest_csv_uses_fresh_file_when_it_is_the_only_one(tmp_path):
    fresh = tmp_path / "mailboxes-20261218-03-00-01.csv"
    fresh.write_text("x", encoding="utf-8")
    os.utime(fresh, (9950, 9950))
    assert agent.newest_csv(str(tmp_path), now=10000.0) == str(fresh)


def test_newest_csv_settled_file_wins_over_older_settled(tmp_path):
    older = tmp_path / "mailboxes-a.csv"
    newer = tmp_path / "mailboxes-b.csv"
    for path in (older, newer):
        path.write_text("x", encoding="utf-8")
    os.utime(older, (1000, 1000))
    os.utime(newer, (2000, 2000))
    assert agent.newest_csv(str(tmp_path), now=10000.0) == str(newer)


def test_build_section_reports_csv_error(zurt, monkeypatch):
    import csv

    def broken(_handle):
        raise csv.Error("line contains NUL")

    monkeypatch.setattr(agent.csv, "reader", broken)
    s = agent.build_section({"data_dir": zurt.data, "zurt_conf_dir": zurt.conf}, now=1.0)
    assert s["error"] == f"cannot read {zurt.csv}: line contains NUL"


def test_read_zurt_conf_false_and_missing(tmp_path):
    (tmp_path / "zurt.properties").write_text("account.level.data=false\n", encoding="utf-8")
    (tmp_path / ".version").write_text("1.2.3\n", encoding="utf-8")
    assert agent.read_zurt_conf(str(tmp_path)) == (False, "1.2.3")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert agent.read_zurt_conf(str(empty)) == (None, None)


def test_build_section_ok(zurt):
    s = agent.build_section({"data_dir": zurt.data, "zurt_conf_dir": zurt.conf}, now=1000.0)
    assert s["format"] == 1 and s["error"] is None and s["account_level_data"] is True
    assert s["file"] == zurt.csv
    assert s["file_mtime"] == os.stat(zurt.csv).st_mtime
    assert s["now"] == 1000.0
    assert s["zurt_version"] == "1.0.10.1760530105"
    assert len(s["features"]) == 18 and len(s["rows"]) == 2
    assert s["skipped_rows"] == 0


def test_build_section_missing_dir(tmp_path):
    s = agent.build_section(
        {"data_dir": str(tmp_path / "nope"), "zurt_conf_dir": str(tmp_path)}, now=1.0)
    assert s["rows"] == [] and s["error"] == f"data directory {tmp_path / 'nope'} not found"


def test_build_section_no_csv(tmp_path):
    s = agent.build_section({"data_dir": str(tmp_path), "zurt_conf_dir": str(tmp_path)}, now=1.0)
    assert s["error"] == f"no mailboxes-*.csv in {tmp_path}"
    assert s["file"] is None and s["rows"] == []


def test_build_section_unreadable_csv(zurt):
    zurt.csv_path.write_bytes(b"\xff\xfe\x00bad")
    s = agent.build_section({"data_dir": zurt.data, "zurt_conf_dir": zurt.conf}, now=1.0)
    assert s["error"].startswith(f"cannot read {zurt.csv}: ")
    assert s["rows"] == []


def test_main_prints_header_and_one_json_line(zurt, monkeypatch, capsys, tmp_path):
    confdir = tmp_path / "etc"
    confdir.mkdir()
    (confdir / "oposs_zimbra_licences.json").write_text(
        json.dumps({"data_dir": zurt.data, "zurt_conf_dir": zurt.conf}), encoding="utf-8")
    monkeypatch.setenv("MK_CONFDIR", str(confdir))
    assert agent.main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert lines[0] == "<<<oposs_zimbra_licences:sep(0)>>>"
    section = json.loads(lines[1])
    assert section["error"] is None and len(section["rows"]) == 2
    assert "@" not in lines[1]


def test_load_config_defaults_on_missing_and_invalid(tmp_path):
    assert agent.load_config(str(tmp_path / "missing.json")) == agent.DEFAULTS
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert agent.load_config(str(bad)) == agent.DEFAULTS
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"data_dir": "/x"}), encoding="utf-8")
    assert agent.load_config(str(good)) == {"data_dir": "/x", "zurt_conf_dir": "/opt/zurt/conf"}
