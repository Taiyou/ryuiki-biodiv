"""Validate a draft bundle against the schema and the biodiversity rules.

A bundle is a directory:

    <bundle>/metadata.json   # schema: draft-bundle.schema.json
    <bundle>/resources/...   # data (role "data")
    <bundle>/process/...     # process records (role "process-record"), at least one

Every finding is an Issue with a stable `code`, so tests (and the TypeScript
port in ryuiki-opendata) can compare results. Policy values live in rules.yaml.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from importlib import resources as importlib_resources
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    level: str = "error"  # "error" fails the bundle, "warning" does not


@dataclass
class Report:
    bundle: str
    issues: list[Issue]

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def codes(self) -> set[str]:
        return {i.code for i in self.issues if i.level == "error"}

    def to_dict(self) -> dict[str, Any]:
        return {"bundle": self.bundle, "ok": self.ok, "issues": [asdict(i) for i in self.issues]}


def _package_file(name: str) -> str:
    return importlib_resources.files("bio_rules").joinpath(name).read_text(encoding="utf-8")


def load_rules() -> dict[str, Any]:
    return yaml.safe_load(_package_file("rules.yaml"))


def load_schema() -> dict[str, Any]:
    return json.loads(_package_file("draft-bundle.schema.json"))


def load_registry(path: Path) -> dict[str, dict[str, Any]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {s["id"]: s for s in data["sources"]}


def load_sensitive(path: Path) -> tuple[set[str], set[str]]:
    """Sensitive-species list: CSV with a `taxonKey` and/or `scientificName` column."""
    keys: set[str] = set()
    names: set[str] = set()
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("taxonKey"):
                keys.add(row["taxonKey"].strip())
            if row.get("scientificName"):
                names.add(row["scientificName"].strip().lower())
    return keys, names


def _read_records(path: Path, fmt: str) -> list[dict[str, Any]]:
    if fmt == "csv":
        with path.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    if fmt == "geojson":
        data = json.loads(path.read_text(encoding="utf-8"))
        return [feat.get("properties") or {} for feat in data.get("features", [])]
    return []


def validate_bundle(
    bundle_dir: Path,
    registry_path: Path,
    upstream_path: Path | None = None,
    sensitive_path: Path | None = None,
) -> Report:
    rules = load_rules()
    issues: list[Issue] = []
    report = Report(bundle=str(bundle_dir), issues=issues)

    meta_path = bundle_dir / "metadata.json"
    if not meta_path.is_file():
        issues.append(Issue("missing_metadata", "metadata.json not found"))
        return report
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    # 1. Structure (JSON Schema). Stop here if the shape is wrong.
    validator = Draft202012Validator(load_schema(), format_checker=FormatChecker())
    for err in sorted(validator.iter_errors(meta), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in err.path) or "(root)"
        issues.append(Issue("schema", f"{where}: {err.message}"))
    if issues:
        return report

    extras = meta["extras"]

    # 2. Source registry: derived data only from human-approved sources.
    registry = load_registry(registry_path)
    source = registry.get(extras["bio_source_id"])
    if source is None:
        issues.append(Issue("unknown_source", f"bio_source_id {extras['bio_source_id']!r} is not in the registry"))
    elif extras["bio_distribution"] == "derived":
        if not source.get("human_approved"):
            issues.append(Issue("source_not_approved", f"{source['id']} is not human_approved for derived data"))
        if source.get("distribution") != "derived":
            issues.append(
                Issue("source_not_derivable", f"{source['id']} is registered as {source.get('distribution')!r}")
            )
    elif source.get("distribution") == "excluded":
        issues.append(Issue("source_excluded", f"{source['id']} is excluded in the registry"))

    # 3. Watershed ID version must match the pinned upstream release.
    if upstream_path and "watershed_id_version" in extras:
        upstream = json.loads(upstream_path.read_text(encoding="utf-8"))
        if extras["watershed_id_version"] != upstream["watershed_id_version"]:
            issues.append(
                Issue(
                    "watershed_version_mismatch",
                    f"{extras['watershed_id_version']} != pinned {upstream['watershed_id_version']}",
                )
            )

    # 4. Credit: notes repeat it; clip also credits the watershed polygons.
    if extras["credit"] not in meta["notes"]:
        issues.append(Issue("credit_not_in_notes", "notes must contain the same text as extras.credit"))
    if extras["watershed_tagging"] == "clip":
        for word in rules["clip_credit_must_mention"]:
            if word not in extras["credit"]:
                issues.append(Issue("clip_credit_missing", f"credit must mention {word} when tagging is clip"))

    # 5. Resources: files exist, sizes, process record, link-only has no data.
    data_resources = []
    process_count = 0
    for res in meta["resources"]:
        path = bundle_dir / res["path"]
        if not path.is_file():
            issues.append(Issue("resource_missing", f"{res['path']} does not exist"))
            continue
        size = path.stat().st_size
        if size > rules["max_file_bytes"]:
            issues.append(Issue("resource_too_large", f"{res['path']} is {size} bytes"))
        if res["format"] == "geojson" and size > rules["max_geojson_bytes"]:
            issues.append(Issue("geojson_too_large", f"{res['path']} is over the map-display limit"))
        if res["role"] == "process-record":
            process_count += 1
        else:
            data_resources.append((path, res))
    if process_count == 0:
        issues.append(Issue("no_process_record", "at least one process record (role process-record) is required"))
    if extras["bio_distribution"] == "link-only" and data_resources:
        issues.append(Issue("link_only_has_data", "link-only bundles must not carry data resources"))
    if extras["bio_distribution"] == "derived" and not data_resources:
        issues.append(Issue("derived_without_data", "derived bundles need at least one data resource"))

    # 6. Record-level checks on data resources (Darwin Core columns).
    cols = rules["columns"]
    allowed_licenses = set(rules["allowed_record_licenses"])
    declared_licenses = set(extras.get("bio_record_licenses", []))
    for lic in declared_licenses - allowed_licenses:
        issues.append(Issue("record_license_not_allowed", f"bio_record_licenses contains {lic}"))

    sensitive_keys: set[str] = set()
    sensitive_names: set[str] = set()
    if sensitive_path:
        sensitive_keys, sensitive_names = load_sensitive(sensitive_path)
    elif (
        extras["bio_sensitive_handling"] == "none-found"
        and extras["bio_location_precision"] in rules["fine_precisions"]
    ):
        issues.append(
            Issue("sensitive_unchecked", "none-found needs a sensitive-species list (--sensitive) to be checked")
        )

    fine = extras["bio_location_precision"] in rules["fine_precisions"]
    for path, res in data_resources:
        records = _read_records(path, res["format"])
        seen_licenses = set()
        for i, rec in enumerate(records):
            lic = rec.get(cols["license"])
            if lic:
                seen_licenses.add(lic)
                if lic not in allowed_licenses:
                    issues.append(Issue("record_license_not_allowed", f"{res['path']} record {i}: {lic}"))
            if not (sensitive_keys or sensitive_names) or not fine:
                continue
            key = str(rec.get(cols["taxon_key"], "")).strip()
            name = str(rec.get(cols["scientific_name"], "")).strip().lower()
            if key in sensitive_keys or (name and name in sensitive_names):
                try:
                    unc = float(rec.get(cols["uncertainty"]) or 0)
                except ValueError:
                    unc = 0.0
                if unc < rules["sensitive_min_uncertainty_m"]:
                    issues.append(
                        Issue(
                            "sensitive_location_exposed",
                            f"{res['path']} record {i}: sensitive taxon at uncertainty {unc} m",
                        )
                    )
                elif extras["bio_sensitive_handling"] == "none-found":
                    issues.append(
                        Issue("sensitive_handling_wrong", f"{res['path']} record {i}: sensitive taxon present")
                    )
        undeclared = seen_licenses - declared_licenses
        if undeclared:
            issues.append(
                Issue("record_license_undeclared", f"{res['path']}: {sorted(undeclared)} not in bio_record_licenses")
            )

    return report
