from datetime import datetime, timezone

import pytest

from space_model.sources import gaia_dr3


RETRIEVED = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
SOURCE_ID = "5853498713190525696"


def _identity():
    return {
        "oid": "123456",
        "main_id": "Proxima Cen",
        "otype": "*",
        "gaia_dr3_identifier": f"Gaia DR3 {SOURCE_ID}",
        "gaia_source_id": SOURCE_ID,
        "query_url": "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync?fixture=1",
        "queried_identifier": "Proxima Centauri",
    }


def _gaia_row():
    return {
        "source_id": SOURCE_ID,
        "designation": f"Gaia DR3 {SOURCE_ID}",
        "astrometric_params_solved": "31",
        "ref_epoch": "2016.0",
        "ra": "217.392321",
        "ra_error": "0.025",
        "dec": "-62.676075",
        "dec_error": "0.021",
        "parallax": "768.066",
        "parallax_error": "0.023",
        "pmra": "-3781.741",
        "pmra_error": "0.026",
        "pmdec": "769.465",
        "pmdec_error": "0.022",
        "ra_dec_corr": "0.12",
        "ra_parallax_corr": "-0.08",
        "ra_pmra_corr": "0.21",
        "ra_pmdec_corr": "-0.11",
        "dec_parallax_corr": "0.09",
        "dec_pmra_corr": "-0.04",
        "dec_pmdec_corr": "0.18",
        "parallax_pmra_corr": "0.03",
        "parallax_pmdec_corr": "-0.02",
        "pmra_pmdec_corr": "0.07",
        "radial_velocity": "-22.2",
        "radial_velocity_error": "0.1",
        "phot_g_mean_mag": "8.9",
        "ruwe": "1.01",
        "astrometric_excess_noise": "0.0",
        "visibility_periods_used": "18",
    }


def test_simbad_resolution_uses_exact_gaia_cross_id_and_rejects_ambiguity(monkeypatch):
    captured = {}

    def fake_tap(endpoint, query, timeout=60):
        captured["query"] = query
        return ([{
            "oid": "123456",
            "main_id": "Proxima Cen",
            "otype": "*",
            "gaia_dr3_identifier": f"Gaia DR3 {SOURCE_ID}",
        }], "https://example.test/simbad-query")

    monkeypatch.setattr(gaia_dr3, "_tap_csv", fake_tap)
    result = gaia_dr3.resolve_simbad_identifier("Proxima Centauri")

    assert result["gaia_source_id"] == SOURCE_ID
    assert "requested.id = 'Proxima Centauri'" in captured["query"]
    assert "Gaia DR3 %" in captured["query"]


def test_simbad_resolution_does_not_guess_when_cross_id_is_missing(monkeypatch):
    monkeypatch.setattr(
        gaia_dr3,
        "_tap_csv",
        lambda *args, **kwargs: ([{
            "oid": "123456",
            "main_id": "Proxima Cen",
            "otype": "*",
            "gaia_dr3_identifier": "",
        }], "https://example.test/simbad-query"),
    )
    with pytest.raises(gaia_dr3.GaiaDR3Error, match="no Gaia DR3 cross-identification"):
        gaia_dr3.resolve_simbad_identifier("Proxima Centauri")


def test_simbad_resolution_rejects_multiple_gaia_components(monkeypatch):
    monkeypatch.setattr(
        gaia_dr3,
        "_tap_csv",
        lambda *args, **kwargs: ([{
            "oid": "123456",
            "main_id": "Alpha Cen",
            "otype": "**",
            "gaia_dr3_identifier": "Gaia DR3 100",
        }, {
            "oid": "123456",
            "main_id": "Alpha Cen",
            "otype": "**",
            "gaia_dr3_identifier": "Gaia DR3 200",
        }], "https://example.test/simbad-query"),
    )
    with pytest.raises(gaia_dr3.GaiaDR3Error, match="multiple Gaia DR3 sources"):
        gaia_dr3.resolve_simbad_identifier("Alpha Centauri")


def test_gaia_fetch_uses_official_esa_dr3_table_and_exact_source_ids(monkeypatch):
    captured = {}

    def fake_tap(endpoint, query, timeout=60):
        captured["endpoint"] = endpoint
        captured["query"] = query
        return ([{"source_id": SOURCE_ID}], "https://example.test/gaia-query")

    monkeypatch.setattr(gaia_dr3, "_tap_csv", fake_tap)
    rows, _ = gaia_dr3.fetch_gaia_dr3_sources([SOURCE_ID])

    assert rows[0]["source_id"] == SOURCE_ID
    assert captured["endpoint"] == "https://gaia.aip.de/tap/sync"
    assert "FROM gaiadr3.gaia_source" in captured["query"]
    assert f"WHERE source_id IN ({SOURCE_ID})" in captured["query"]


def test_gaia_tap_adds_documented_aip_token_when_configured(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"source_id\n123\n"

    def fake_urlopen(request, timeout=60):
        captured["authorization"] = request.get_header("Authorization")
        return FakeResponse()

    monkeypatch.setenv("GAIA_AIP_TOKEN", "test-token")
    monkeypatch.setattr(gaia_dr3, "urlopen", fake_urlopen)
    rows, _ = gaia_dr3._tap_csv(
        gaia_dr3.GAIA_TAP_URL, "SELECT source_id FROM gaiadr3.gaia_source"
    )

    assert rows == [{"source_id": "123"}]
    assert captured["authorization"] == "Token test-token"


def test_gaia_tap_parses_votable_tabledata(monkeypatch):
    payload = b"""<?xml version="1.0"?>
    <VOTABLE xmlns="http://www.ivoa.net/xml/VOTable/v1.3">
      <RESOURCE type="results"><TABLE>
        <FIELD name="source_id" datatype="long"/>
        <FIELD name="ra" datatype="double"/>
        <DATA><TABLEDATA><TR><TD>123456789</TD><TD>12.5</TD></TR></TABLEDATA></DATA>
      </TABLE></RESOURCE>
    </VOTABLE>"""

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return payload

    captured = {}

    def fake_urlopen(request, timeout=60):
        captured["url"] = request.full_url
        return FakeResponse()

    monkeypatch.setattr(gaia_dr3, "urlopen", fake_urlopen)
    rows, _ = gaia_dr3._tap_csv(
        gaia_dr3.GAIA_TAP_URL, "SELECT source_id, ra FROM gaiadr3.gaia_source"
    )

    assert rows == [{"source_id": "123456789", "ra": "12.5"}]
    assert "FORMAT=votable" in captured["url"]


def test_gaia_normalization_preserves_identity_astrometry_errors_and_correlations():
    bundle = gaia_dr3.normalize_gaia_star(
        _identity(), _gaia_row(), accessed_at=RETRIEVED,
        gaia_query_url="https://example.test/gaia-query",
    )
    assert bundle["objects"][0]["object_id"] == "simbad.oid.123456"
    assert bundle["objects"][0]["canonical_name"] == "Proxima Cen"
    assert "Proxima Centauri" in bundle["objects"][0]["alternate_names"]
    assert {item["catalog"] for item in bundle["objects"][0]["catalog_identifiers"]} == {
        "SIMBAD OID", "Gaia DR3 source_id"
    }
    assert len(bundle["measurements"]) == 6
    ra = next(item for item in bundle["measurements"] if item["measurement_id"].endswith(".ra"))
    assert ra["unit"] == "deg"
    assert ra["uncertainty"]["unit"] == "mas"
    assert ra["uncertainty"]["correlations"]["parallax"] == -0.08
    parallax = next(item for item in bundle["measurements"] if item["quantity"] == "parallax")
    assert parallax["uncertainty"]["lower"] == 0.023
    assert "not corrected" in bundle["sources"][1]["notes"]
    assert bundle["reference_frames"][0]["time_standard"] == "TCB"
    assert bundle["reference_frames"][0]["reference_epoch"] == "J2016.0"


def test_gaia_normalization_rejects_wrong_release_epoch_and_incomplete_solution():
    row = _gaia_row()
    row["ref_epoch"] = "2015.5"
    with pytest.raises(gaia_dr3.GaiaDR3Error, match="unexpected reference epoch"):
        gaia_dr3.normalize_gaia_star(_identity(), row, accessed_at=RETRIEVED)

    row = _gaia_row()
    row["astrometric_params_solved"] = "3"
    with pytest.raises(gaia_dr3.GaiaDR3Error, match="five- or six-parameter"):
        gaia_dr3.normalize_gaia_star(_identity(), row, accessed_at=RETRIEVED)


def test_fetch_stellar_catalog_unions_gaia_provenance_on_shared_frame(monkeypatch):
    identities = [_identity(), {
        **_identity(),
        "oid": "789012",
        "main_id": "Barnard's Star",
        "gaia_source_id": "100",
        "gaia_dr3_identifier": "Gaia DR3 100",
        "queried_identifier": "Barnard's Star",
    }]
    rows = [_gaia_row(), {**_gaia_row(), "source_id": "100", "designation": "Gaia DR3 100"}]
    monkeypatch.setattr(gaia_dr3, "resolve_simbad_identifier", lambda name, timeout=60: identities.pop(0))
    monkeypatch.setattr(gaia_dr3, "fetch_gaia_dr3_sources", lambda ids, timeout=60: (rows, "https://example.test/gaia-query"))

    bundle = gaia_dr3.fetch_stellar_catalog(
        ["Proxima Centauri", "Barnard's Star"], accessed_at=RETRIEVED
    )
    assert len(bundle["objects"]) == 2
    assert len(bundle["reference_frames"]) == 1
    assert len(bundle["reference_frames"][0]["source_ids"]) == 2
    assert len(bundle["measurements"]) == 12


def test_gaia_bundle_passes_canonical_schema_validation(tmp_path):
    from pathlib import Path
    from space_model.validation import validate_bundle

    bundle = gaia_dr3.normalize_gaia_star(
        _identity(), _gaia_row(), accessed_at=RETRIEVED,
        gaia_query_url="https://example.test/gaia-query",
    )
    schema_dir = Path(__file__).resolve().parents[1] / "model" / "schema"
    assert validate_bundle(bundle, schema_dir) == []


def test_gaia_validator_rejects_missing_component_and_frame_mismatch():
    from pathlib import Path
    from space_model.validation import validate_bundle

    bundle = gaia_dr3.normalize_gaia_star(
        _identity(), _gaia_row(), accessed_at=RETRIEVED,
        gaia_query_url="https://example.test/gaia-query",
    )
    bundle["measurements"] = [
        item for item in bundle["measurements"] if not item["measurement_id"].endswith(".dec")
    ]
    bundle["reference_frames"][0]["time_standard"] = "UTC"
    errors = validate_bundle(bundle, Path(__file__).resolve().parents[1] / "model" / "schema")
    assert any("missing components .dec" in error for error in errors)
    assert any("frame metadata must be ICRS, J2016.0, and TCB" in error for error in errors)

def test_zero_over_zero_radial_velocity_placeholder_is_not_imported_as_measurement():
    row = _gaia_row()
    row["radial_velocity"] = "0"
    row["radial_velocity_error"] = "0"
    bundle = gaia_dr3.normalize_gaia_star(_identity(), row, accessed_at=RETRIEVED)
    assert not any(item["quantity"] == "velocity" for item in bundle["measurements"])
