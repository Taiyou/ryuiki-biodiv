"""Each rule has one passing fixture and one mutation that must fail with a stable code.

These cases are the reference for the TypeScript port in ryuiki-opendata:
the same fixture + mutation must give the same error code there.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from bio_rules.__main__ import main
from bio_rules.validate import validate_bundle

FIXTURES = Path(__file__).parent / "fixtures"
REGISTRY = FIXTURES / "registry.yaml"
UPSTREAM = FIXTURES / "upstream.json"
SENSITIVE = FIXTURES / "sensitive.csv"
REPO_ROOT = Path(__file__).resolve().parents[3]


def copy_bundle(tmp_path: Path, name: str) -> Path:
    dst = tmp_path / name
    shutil.copytree(FIXTURES / name, dst)
    return dst


def edit_meta(bundle: Path, change: Callable[[dict], None]) -> None:
    path = bundle / "metadata.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    change(meta)
    path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def edit_records(bundle: Path, change: Callable[[list[dict]], None]) -> None:
    path = bundle / "resources" / "occurrences.geojson"
    data = json.loads(path.read_text(encoding="utf-8"))
    change([f["properties"] for f in data["features"]])
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def run(bundle: Path, sensitive: Path | None = SENSITIVE):
    return validate_bundle(bundle, REGISTRY, UPSTREAM, sensitive)


@pytest.mark.parametrize("name", ["derived-ok", "link-only-ok"])
def test_fixtures_pass(tmp_path: Path, name: str) -> None:
    report = run(copy_bundle(tmp_path, name))
    assert report.ok, report.to_dict()


def set_extra(key: str, value):
    return lambda m: m["extras"].__setitem__(key, value)


def drop_extra(key: str):
    return lambda m: m["extras"].pop(key)


META_CASES = [
    ("name without ws-bio- prefix", lambda m: m.__setitem__("name", "ws-gbif-sagami"), "schema"),
    ("upper-case name", lambda m: m.__setitem__("name", "ws-bio-Sagami"), "schema"),
    ("new key without bio_ prefix", set_extra("taxon_keys", ["1"]), "schema"),
    ("unknown tagging value", set_extra("watershed_tagging", "buffer"), "schema"),
    ("mesh-overlap without datum", set_extra("watershed_tagging", "mesh-overlap"), "schema"),
    ("clip without clip_geometry", drop_extra("clip_geometry"), "schema"),
    ("watershed_ids without version", drop_extra("watershed_id_version"), "schema"),
    ("non-numeric taxon key", set_extra("bio_taxon_keys", ["Animalia"]), "schema"),
    ("bad basisOfRecord", set_extra("bio_basis_of_record", ["SIGHTING"]), "schema"),
    ("bad date range", set_extra("bio_event_date_range", "2000-2025"), "schema"),
    ("retrieved_at without time", set_extra("retrieved_at", "2026-12-01"), "schema"),
    ("missing sensitive handling", drop_extra("bio_sensitive_handling"), "schema"),
    ("unknown source", set_extra("bio_source_id", "nowhere"), "unknown_source"),
    ("derived from link-only source", set_extra("bio_source_id", "anemone-db"), "source_not_approved"),
    ("watershed version differs from pin", set_extra("watershed_id_version", "v1"), "watershed_version_mismatch"),
    ("credit missing from notes", lambda m: m.__setitem__("notes", "説明だけ"), "credit_not_in_notes"),
    ("clip credit without J-FlwDir", set_extra("credit", "GBIF.org"), "clip_credit_missing"),
    (
        "NC declared",
        set_extra("bio_record_licenses", ["CC0_1_0", "CC_BY_4_0", "CC_BY_NC_4_0"]),
        "record_license_not_allowed",
    ),
    ("licence used but not declared", set_extra("bio_record_licenses", ["CC0_1_0"]), "record_license_undeclared"),
    (
        "resource file missing",
        lambda m: m["resources"].append({"path": "resources/none.csv", "role": "data", "format": "csv"}),
        "resource_missing",
    ),
    ("no process record", lambda m: m.__setitem__("resources", m["resources"][:1]), "no_process_record"),
    ("derived without data", lambda m: m.__setitem__("resources", m["resources"][1:]), "derived_without_data"),
]


@pytest.mark.parametrize(("label", "change", "code"), META_CASES, ids=[c[0] for c in META_CASES])
def test_metadata_rules(tmp_path: Path, label: str, change, code: str) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_meta(bundle, change)
    report = run(bundle)
    assert not report.ok
    assert code in report.codes(), report.to_dict()


def test_link_only_must_not_carry_data(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "link-only-ok")
    (bundle / "resources").mkdir()
    (bundle / "resources" / "x.csv").write_text("taxonKey\n1\n", encoding="utf-8")
    edit_meta(bundle, lambda m: m["resources"].append({"path": "resources/x.csv", "role": "data", "format": "csv"}))
    assert "link_only_has_data" in run(bundle).codes()


def test_excluded_source_rejected_even_link_only(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "link-only-ok")
    edit_meta(bundle, set_extra("bio_source_id", "dropped"))
    assert "source_excluded" in run(bundle).codes()


def test_nc_record_in_data(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_records(bundle, lambda recs: recs[0].__setitem__("license", "CC_BY_NC_4_0"))
    assert "record_license_not_allowed" in run(bundle).codes()


def test_sensitive_point_is_rejected(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_records(bundle, lambda recs: recs[0].update(taxonKey="9000003", scientificName="Synthetica rara"))
    assert "sensitive_location_exposed" in run(bundle).codes()


def test_sensitive_matched_by_name_only(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_records(bundle, lambda recs: recs[0].update(taxonKey="", scientificName="synthetica RARA"))
    assert "sensitive_location_exposed" in run(bundle).codes()


def test_sensitive_generalized_passes_when_declared(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_records(bundle, lambda recs: recs[0].update(taxonKey="9000003", coordinateUncertaintyInMeters=10000))
    edit_meta(bundle, set_extra("bio_sensitive_handling", "generalized"))
    report = run(bundle)
    assert report.ok, report.to_dict()


def test_sensitive_generalized_but_claimed_none_found(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_records(bundle, lambda recs: recs[0].update(taxonKey="9000003", coordinateUncertaintyInMeters=10000))
    assert "sensitive_handling_wrong" in run(bundle).codes()


def test_none_found_needs_a_sensitive_list(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    assert "sensitive_unchecked" in run(bundle, sensitive=None).codes()


def test_coarse_precision_skips_sensitive_check(tmp_path: Path) -> None:
    bundle = copy_bundle(tmp_path, "derived-ok")
    edit_records(bundle, lambda recs: recs[0].update(taxonKey="9000003"))
    edit_meta(bundle, set_extra("bio_location_precision", "mesh-10km"))
    assert run(bundle).ok


def test_cli_exit_codes(tmp_path: Path, capsys) -> None:
    ok = copy_bundle(tmp_path, "derived-ok")
    args = [
        "validate",
        str(ok),
        "--registry",
        str(REGISTRY),
        "--upstream",
        str(UPSTREAM),
        "--sensitive",
        str(SENSITIVE),
    ]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)[0]["ok"] is True
    edit_meta(ok, set_extra("bio_source_id", "nowhere"))
    assert main(args) == 1
    issues = json.loads(capsys.readouterr().out)[0]["issues"]
    assert [i["code"] for i in issues] == ["unknown_source"]


def test_repo_registry_is_well_formed() -> None:
    """The real registry: unique ids, known values, and nothing approved by an agent."""
    import yaml

    data = yaml.safe_load((REPO_ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))
    ids = [s["id"] for s in data["sources"]]
    assert len(ids) == len(set(ids))
    for s in data["sources"]:
        assert s["distribution"] in {"derived", "link-only", "excluded", "undecided"}
        assert s["license_status"] in {"confirmed", "unconfirmed"}
        assert isinstance(s["human_approved"], bool)
        if s["human_approved"]:
            assert s["license_status"] == "confirmed", f"{s['id']}: approved without a confirmed licence"
