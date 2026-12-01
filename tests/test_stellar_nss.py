import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NSS_PATH = ROOT / "tools" / "fetch-gaia-nss.py"
SPEC = importlib.util.spec_from_file_location("fetch_gaia_nss", NSS_PATH)
NSS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(NSS)


def minimal_catalog():
    objects = []
    for index in range(10):
        sid = str(1000 + index)
        objects.append({
            "object_id": f"star-{index}",
            "canonical_name": f"Star {index}",
            "alternate_names": [f"Star {index}"],
            "catalog_identifiers": [{"catalog": "Gaia DR3 source_id", "identifier": sid}],
        })
    return {"objects": objects}


def test_nss_crossmatch_retains_multiple_rows_and_explicit_empty_table_results():
    catalog = minimal_catalog()

    def fetcher(table, source_ids):
        assert len(source_ids) == 10
        if table == "gaia_source":
            return [{"source_id": sid, "ra": "1.0", "ruwe": "1.0"} for sid in source_ids]
        if table == "nss_two_body_orbit":
            return [
                {"source_id": "1000", "solution_id": "11", "nss_solution_type": "Orbital"},
                {"source_id": "1000", "solution_id": "12", "nss_solution_type": "OrbitalAlternative"},
                {"source_id": "1003", "solution_id": "13", "nss_solution_type": "SB1"},
            ]
        return []

    report = NSS.build_crossmatch(catalog, fetcher, retrieved_at="2026-12-01T00:00:00+00:00")
    assert report["source_id_count"] == 10
    assert report["gaia_source_identity_check"]["matched_source_count"] == 10
    assert len(report["objects"]) == 10
    assert len(report["objects"][0]["tables"]["nss_two_body_orbit"]) == 2
    assert report["objects"][0]["tables"]["nss_two_body_orbit"][1]["solution_id"] == "12"
    assert report["objects"][1]["tables"]["nss_two_body_orbit"] == []
    assert report["tables"]["nss_two_body_orbit"]["row_count"] == 3
    assert all(value["query_status"] == "complete" for value in report["tables"].values())


def test_nss_csv_parser_rejects_unrequested_source_ids():
    try:
        NSS.parse_csv_rows("source_id,solution_id\n9999,1\n", {"1000"})
    except ValueError as error:
        assert "unexpected source_id" in str(error)
    else:
        raise AssertionError("Unexpected Gaia source IDs must fail closed")


def test_nss_csv_parser_preserves_ids_and_null_values():
    rows = NSS.parse_csv_rows("source_id,solution_id,period\n5853498713190525696,42,\n", {"5853498713190525696"})
    assert rows == [{"source_id": "5853498713190525696", "solution_id": "42", "period": None}]


def test_nss_crossmatch_fails_when_any_catalog_source_id_is_absent_from_gaia_source():
    catalog = minimal_catalog()

    def fetcher(table, source_ids):
        if table == "gaia_source":
            return [{"source_id": sid} for sid in source_ids[:-1]]
        return []

    try:
        NSS.build_crossmatch(catalog, fetcher, retrieved_at="2026-12-01T00:00:00+00:00")
    except ValueError as error:
        assert "identity check failed" in str(error)
    else:
        raise AssertionError("Missing Gaia source identities must fail closed")
