import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "fetch-61cyg-orbit-inputs.py"
SPEC = importlib.util.spec_from_file_location("fetch_61cyg_orbit_inputs", SCRIPT)
FETCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FETCH)


def test_vizier_tsv_parser_reads_comment_prefixed_header_and_preserves_columns():
    payload = (
        "# VizieR response metadata\n"
        "#recno\tStar\tYear\trho\te_rho\ttheta\te_theta\tflag\n"
        "101\t61 Cyg AB\t2016.0\t31.5\t0.001\t150.0\t0.01\tA\n"
        "102\tOther star\t2016.0\t1.5\t0.001\t20.0\t0.01\tB\n"
    )
    rows = FETCH._header_and_rows(payload, FETCH.RELATIVE_REQUIRED)
    assert len(rows) == 2
    assert rows[0]["recno"] == "101"
    assert rows[0]["flag"] == "A"


def test_relative_astrometry_filter_is_limited_to_61_cyg_labels():
    assert FETCH._is_61_cyg_label("61 Cyg AB")
    assert FETCH._is_61_cyg_label("61Cyg")
    assert not FETCH._is_61_cyg_label("HD 201091")
    assert not FETCH._is_61_cyg_label("other star")


def test_hgca_exact_identity_map_is_fixed_to_both_components():
    assert FETCH.HGCA_IDENTITIES == {
        "104214": "1872046609345556480",
        "104217": "1872046574983497216",
    }


def test_hgca_extract_is_explicitly_not_the_official_orvara_fits_input():
    source = SCRIPT.read_text(encoding="utf-8")
    assert '"full_joint_covariance_confirmed": False' in source
    assert '"orvara_ready": False' in source
    assert FETCH.HGCA_CATALOGUE == "J/ApJS/254/42/catalog"

def test_rv_component_normalization_requires_exact_61_cyg_labels():
    assert FETCH._component_name("61CygA") == "61 Cyg A"
    assert FETCH._component_name("61CygB") == "61 Cyg B"
    assert FETCH._component_name("61 Cyg AB") is None
    assert FETCH._component_name("other star") is None


def test_full_rv_ingestion_keeps_published_zero_points_unapplied():
    source = SCRIPT.read_text(encoding="utf-8")
    assert '"published_instrument_zero_points_applied": False' in source
    assert '"orvara_ready": False' in source

def test_vizier_parser_discards_non_tabular_footer_rows():
    payload = (
        "#recno\\tStar\\tYear\\trho\\te_rho\\ttheta\\te_theta\\n"
        "1\\t61CygniB\\t2016.0\\t31.5\\t0.001\\t150.0\\t0.01\\n"
        "1721 rows\\n"
    )
    rows = FETCH._header_and_rows(payload, FETCH.RELATIVE_REQUIRED)
    assert len(rows) == 1
    assert rows[0]["Star"] == "61CygniB"
