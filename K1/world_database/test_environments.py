"""Acceptance tests for the K1 world-database environment schema.

Run with: python -m pytest K1/world_database/test_environments.py -q

All example entries in this file are inline test fixtures used to exercise
the schema. They are not environment specifications and carry no real-world
values; any source string below is a labeled placeholder.
"""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from jsonschema.validators import validator_for

SCHEMA_PATH = Path(__file__).with_name("environments.schema.json")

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


def _validator():
    return Draft202012Validator(SCHEMA)


def _unknown_uncertainty():
    return {"type": "unknown", "unit": None, "method": None, "value": None, "range": None}


def _absolute_uncertainty(value, unit, method="inline test fixture"):
    return {"type": "absolute", "unit": unit, "method": method, "value": value, "range": None}


def _measurement(**overrides):
    block = {
        "value": None,
        "unit": None,
        "uncertainty": _unknown_uncertainty(),
        "measurement_method": None,
        "source": None,
        "evidence_tier": None,
        "confidence": "unverified",
        "applicable": "pending",
    }
    block.update(overrides)
    return block


def _entry(properties):
    return {
        "schema_version": "1.0.0",
        "environment_id": "ENV-RES-TEST-001",
        "family": "residential",
        "building_type": "residential living space",
        "location": None,
        "properties": properties,
        "source_provenance": {key: None for key in PROVENANCE_KEYS},
        "notes": None,
    }


def _valid_entry():
    return _entry(
        {
            "floor": {
                "material": _measurement(
                    value="concrete",
                    measurement_method="visual identification (inline test fixture)",
                    source="inline test fixture - not a real specification",
                    evidence_tier="published",
                    confidence="medium",
                    applicable=True,
                ),
                "friction": _measurement(
                    value=0.8,
                    unit="dimensionless",
                    uncertainty=_absolute_uncertainty(0.05, "dimensionless"),
                    measurement_method="inline test fixture",
                    source="inline test fixture - not a real specification",
                    evidence_tier="measured",
                    confidence="medium",
                    applicable=True,
                ),
            },
            "stairs": {
                "rise": _measurement(
                    value=0.171,
                    unit="m",
                    uncertainty=_absolute_uncertainty(0.005, "m"),
                    measurement_method="inline test fixture",
                    source="inline test fixture - not a real specification",
                    evidence_tier="derived",
                    confidence="medium",
                    applicable=True,
                ),
            },
            "doors": {
                "width": _measurement(),
            },
        }
    )


def test_schema_loads_as_valid_json_and_valid_json_schema():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert isinstance(schema, dict)
    validator_for(schema).check_schema(schema)


def test_schema_text_contains_no_default_keyword():
    raw = SCHEMA_PATH.read_text(encoding="utf-8")
    assert '"default"' not in raw


def test_valid_example_entry_validates():
    _validator().validate(_valid_entry())


def test_fabricated_measurement_rejected():
    entry = _entry(
        {
            "floor": {
                "friction": _measurement(
                    value=0.8,
                    unit="dimensionless",
                    uncertainty=_unknown_uncertainty(),
                    measurement_method="inline test fixture",
                    source=None,
                    evidence_tier="measured",
                    confidence="high",
                    applicable=True,
                ),
            },
        }
    )
    with pytest.raises(ValidationError):
        _validator().validate(entry)


def test_provisional_assumption_distinguishable_from_measurement():
    def entry_with(tier):
        return _entry(
            {
                "floor": {
                    "friction": _measurement(
                        value=0.8,
                        unit="dimensionless",
                        uncertainty=_unknown_uncertainty(),
                        measurement_method="documented engineering assumption (inline test fixture)",
                        source=None,
                        evidence_tier=tier,
                        confidence="low",
                        applicable=False,
                    ),
                },
            }
        )

    _validator().validate(entry_with("provisional"))
    with pytest.raises(ValidationError):
        _validator().validate(entry_with("measured"))


def test_undeclared_top_level_field_rejected():
    entry = _valid_entry()
    entry["bogus_field"] = "x"
    with pytest.raises(ValidationError):
        _validator().validate(entry)


def test_null_value_unverified_confidence_validates():
    entry = _entry(
        {
            "floor": {
                "material": _measurement(
                    value=None,
                    uncertainty=_unknown_uncertainty(),
                    measurement_method=None,
                    source=None,
                    evidence_tier=None,
                    confidence="unverified",
                    applicable="pending",
                ),
            },
        }
    )
    _validator().validate(entry)


def test_high_confidence_with_null_value_fails():
    entry = _entry(
        {
            "floor": {
                "friction": _measurement(
                    value=None,
                    uncertainty=_unknown_uncertainty(),
                    measurement_method=None,
                    source=None,
                    evidence_tier=None,
                    confidence="high",
                    applicable="pending",
                ),
            },
        }
    )
    with pytest.raises(ValidationError):
        _validator().validate(entry)


def test_undeclared_sub_property_in_category_fails():
    entry = _entry(
        {
            "floor": {
                "unknown_thing": _measurement(
                    value="x",
                    evidence_tier="provisional",
                    confidence="low",
                    applicable=False,
                ),
            },
        }
    )
    with pytest.raises(ValidationError):
        _validator().validate(entry)


def test_uncertainty_type_absolute_rejects_non_null_range():
    entry = _entry(
        {
            "floor": {
                "friction": _measurement(
                    value=0.8,
                    unit="dimensionless",
                    uncertainty={
                        "type": "absolute",
                        "unit": "dimensionless",
                        "method": "inline test fixture",
                        "value": 0.05,
                        "range": {"min": 0.0, "max": 0.1},
                    },
                    source="inline test fixture - not a real specification",
                    evidence_tier="measured",
                    confidence="medium",
                    applicable=True,
                ),
            },
        }
    )
    with pytest.raises(ValidationError):
        _validator().validate(entry)


def test_uncertainty_type_range_rejects_null_range():
    entry = _entry(
        {
            "floor": {
                "friction": _measurement(
                    value=0.8,
                    unit="dimensionless",
                    uncertainty={
                        "type": "range",
                        "unit": "dimensionless",
                        "method": "inline test fixture",
                        "value": None,
                        "range": None,
                    },
                    source="inline test fixture - not a real specification",
                    evidence_tier="measured",
                    confidence="medium",
                    applicable=True,
                ),
            },
        }
    )
    with pytest.raises(ValidationError):
        _validator().validate(entry)


def test_uncertainty_type_unknown_rejects_non_null_value():
    entry = _entry(
        {
            "floor": {
                "friction": _measurement(
                    value=0.8,
                    unit="dimensionless",
                    uncertainty={
                        "type": "unknown",
                        "unit": None,
                        "method": None,
                        "value": 0.05,
                        "range": None,
                    },
                    source="inline test fixture - not a real specification",
                    evidence_tier="measured",
                    confidence="medium",
                    applicable=True,
                ),
            },
        }
    )
    with pytest.raises(ValidationError):
        _validator().validate(entry)
