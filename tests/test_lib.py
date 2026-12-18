import json

from cmk_addons.plugins.oposs_zimbra_licences.lib.zimbra_licences import (
    Account,
    class_counts,
    domains,
    parse_section,
    unknown_classes,
)


def A(domain, cls, cos="c", flags=""):
    return Account(domain, cls, cos, flags)


def payload(**over):
    data = {
        "format": 1, "file": "m.csv", "file_mtime": 1000, "now": 2000,
        "account_level_data": True, "zurt_version": "1.0", "features": ["a", "b"],
        "rows": [], "skipped_rows": 0, "error": None,
    }
    data.update(over)
    return [[json.dumps(data)]]


def test_class_counts_with_unknown_and_empty():
    acc = [A("d", "BE"), A("d", "PE"), A("d", "XE"), A("d", "")]
    assert class_counts(acc) == {"be": 1, "bep": 0, "pe": 1, "se": 0, "total": 4}
    assert unknown_classes(acc) == {"(no class)": 1, "XE": 1}


def test_parse_section_header_only():
    s = parse_section(payload())
    assert s.accounts == () and s.error is None
    assert s.now == 2000.0 and s.file_mtime == 1000.0 and s.features == ("a", "b")


def test_parse_section_with_rows():
    s = parse_section(payload(rows=[["d.example", "BE", "cos1", "10"]], skipped_rows=2))
    assert s.accounts == (Account("d.example", "BE", "cos1", "10"),)
    assert s.skipped_rows == 2


def test_parse_section_rejects_garbage_and_other_format():
    assert parse_section([]) is None
    assert parse_section([[]]) is None
    assert parse_section([["not json"]]) is None
    assert parse_section([["[1, 2]"]]) is None
    assert parse_section(payload(format=2)) is None


def test_domains_sorted_distinct():
    s = parse_section(payload(rows=[["b.example", "BE", "z", ""], ["a.example", "PE", "y", ""],
                                    ["b.example", "SE", "z", ""]]))
    assert domains(s) == ["a.example", "b.example"]
