"""The stored domain list behind the graphs per domain."""

import pytest
from cmk_addons.plugins.oposs_zimbra_licences.lib.domain_metrics import (
    STORE,
    domain_metric,
    load_domains,
    remember_domains,
)


@pytest.fixture
def site(monkeypatch, tmp_path):
    monkeypatch.setenv("OMD_ROOT", str(tmp_path))
    return tmp_path


def test_metric_name_has_no_rejected_characters():
    assert domain_metric("My-Mail.example", "be") == (
        "oposs_zimbra_licences_domain_my-mail.example_be")
    assert domain_metric("a b:c/d\\e=f", "pe") == "oposs_zimbra_licences_domain_a_b_c_d_e_f_pe"


def test_without_a_site_nothing_is_stored(monkeypatch):
    monkeypatch.delenv("OMD_ROOT", raising=False)
    remember_domains(["a.example"])
    assert load_domains() == []


def test_domains_are_added_and_kept(site):
    remember_domains(["b.example", "a.example", ""])
    remember_domains(["c.example"])
    assert load_domains() == ["a.example", "b.example", "c.example"]
    assert [p.name for p in (site / STORE).parent.iterdir()] == ["domains.json"]


def test_known_domains_do_not_rewrite_the_file(site):
    remember_domains(["a.example"])
    before = (site / STORE).stat().st_ino
    remember_domains(["a.example"])
    assert (site / STORE).stat().st_ino == before


@pytest.mark.parametrize("text", ["", "{", "{}", "[1, null]"])
def test_broken_file_counts_as_empty_and_heals(site, text):
    (site / STORE).parent.mkdir(parents=True)
    (site / STORE).write_text(text)
    assert load_domains() == []
    remember_domains(["a.example"])
    assert load_domains() == ["a.example"]
