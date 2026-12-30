"""Coverage integrity tests for the K1 controlled_testing environment entries.

Run with: python -m pytest K1/world_database/controlled_testing/test_controlled_testing_entries.py -q

Each test walks the real entries in this directory. They are data-structure
and evidence-integrity checks only: they prove the entries carry their
provenance honestly and never misrepresent a regulatory requirement as a
measured condition. They do not certify environmental accuracy.
"""

import json
import re
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).with_name("..").joinpath("environments.schema.json").resolve()
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
PROVENANCE_KEYS = [
    "publisher",
    "publication_date",
    "document_version",
    "original_url",
    "source_type",
    "extracted_parameters",
    "applicability",
    "confidence_limitations",
    "evidence_tier",
]
REGULATORY_KEYWORDS = (
    "bis",
    "standard",
    "code",
    "regulatory",
    "requirement",
    "minimum",
    "regulatory requirement",
)
DERIVED_MARKERS = ("derived", "computed", "calculated", "formula")
PROVISIONAL_MARKERS = (
    "provisional",
    "assumption",
    "best-effort",
    "placeholder",
    "estimated",
    "assumed",
)

ENTRIES = sorted(Path(__file__).parent.glob("*.json"))


def _load():
    return [(p.name, json.loads(p.read_text(encoding="utf-8"))) for p in ENTRIES]


def _blocks(entry):
    for category, props in entry["properties"].items():
        for sub_property, block in props.items():
            yield category, sub_property, block


def _source_text(entry, block):
    parts = [str(block.get("source") or "")]
    for key, value in entry["source_provenance"].items():
        if value:
            parts.append(str(value))
    if entry.get("notes"):
        parts.append(str(entry["notes"]))
    return " ".join(parts)


def _block_source(entry, block):
    return str(block.get("source") or "")


def _applicability(entry):
    return str(entry["source_provenance"].get("applicability") or "")


def _notes(entry):
    return str(entry.get("notes") or "")


def test_entries_exist_and_are_not_empty():
    entries = _load()
    assert entries, "expected at least one controlled_testing entry"
    for name, entry in entries:
        assert entry["family"] == "controlled_testing", name
        assert re.match(r"^ENV-CT-", entry["environment_id"]), name


def test_every_entry_validates_against_schema():
    validator = Draft202012Validator(SCHEMA)
    for name, entry in _load():
        errors = list(validator.iter_errors(entry))
        assert not errors, f"{name}: {errors[0].message if errors else ''}"


def test_every_entry_carries_all_nine_provenance_keys():
    for name, entry in _load():
        provenance = entry["source_provenance"]
        for key in PROVENANCE_KEYS:
            assert key in provenance, f"{name}: missing provenance key {key}"


def test_null_value_blocks_are_null_tier_unverified():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            if block["value"] is None:
                assert block["evidence_tier"] is None, f"{name}.{category}.{sub_property}"
                assert block["confidence"] == "unverified", f"{name}.{category}.{sub_property}"
                assert block["source"] is None, f"{name}.{category}.{sub_property}"


def test_populated_blocks_carry_source_and_tier():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            if block["evidence_tier"] in ("measured", "published", "derived"):
                assert block["source"], f"{name}.{category}.{sub_property}: missing source"
                assert block["value"] is not None, f"{name}.{category}.{sub_property}: missing value"


def test_derived_blocks_identify_their_derivation():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            if block["evidence_tier"] == "derived":
                text = _block_source(entry, block).lower() + " " + _notes(entry).lower()
                assert any(marker in text for marker in DERIVED_MARKERS), (
                    f"{name}.{category}.{sub_property}: source or notes must identify the derivation"
                )


def test_provisional_blocks_identify_their_assumption():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            if block["evidence_tier"] == "provisional":
                text = _block_source(entry, block).lower() + " " + _notes(entry).lower()
                assert any(marker in text for marker in PROVISIONAL_MARKERS), (
                    f"{name}.{category}.{sub_property}: source or notes must identify the assumption"
                )


def test_measured_blocks_do_not_cite_regulatory_context():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            if block["evidence_tier"] == "measured":
                text = (_block_source(entry, block) + " " + _applicability(entry)).lower()
                assert not any(kw in text for kw in REGULATORY_KEYWORDS), (
                    f"{name}.{category}.{sub_property}: measured block cites regulatory context"
                )


def test_regulatory_sourced_blocks_are_not_measured():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            text = _block_source(entry, block).lower() + " " + _applicability(entry).lower()
            if any(kw in text for kw in REGULATORY_KEYWORDS):
                assert block["evidence_tier"] != "measured", (
                    f"{name}.{category}.{sub_property}: regulatory source labelled as measured"
                )


def test_populated_blocks_have_applicable_flag():
    for name, entry in _load():
        for category, sub_property, block in _blocks(entry):
            if block["evidence_tier"] in ("measured", "published", "derived", "provisional"):
                assert block["applicable"] in (True, False, "pending"), (
                    f"{name}.{category}.{sub_property}: applicable must be true/false/pending"
                )
                assert block["measurement_method"], (
                    f"{name}.{category}.{sub_property}: measurement_method missing"
                )


def test_undeclared_top_level_field_rejected():
    validator = Draft202012Validator(SCHEMA)
    for name, entry in _load():
        bad = dict(entry)
        bad["undeclared_field"] = "x"
        errors = list(validator.iter_errors(bad))
        assert errors, f"{name}: expected undeclared top-level field to be rejected"


def test_undeclared_sub_property_in_category_fails():
    validator = Draft202012Validator(SCHEMA)
    for name, entry in _load():
        bad = json.loads(json.dumps(entry))
        for category, props in bad["properties"].items():
            props["undeclared_sub_property"] = {
                "value": 1,
                "unit": "m",
                "uncertainty": {
                    "type": "unknown",
                    "unit": None,
                    "method": None,
                    "value": None,
                    "range": None,
                },
                "measurement_method": None,
                "source": None,
                "evidence_tier": None,
                "confidence": "unverified",
                "applicable": "pending",
            }
            break
        errors = list(validator.iter_errors(bad))
        assert errors, f"{name}: expected undeclared sub-property in category to be rejected"
