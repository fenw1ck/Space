import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "fetch-61cyg-rv.py"
SPEC = importlib.util.spec_from_file_location("fetch_61_cyg_rv", SCRIPT)
FETCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FETCH)


def test_target_normalization_uses_eight_character_vizier_labels():
    assert FETCH.normalize_target("61 Cyg B") == "61 Cyg B"
    assert FETCH.normalize_target("61 Cygni B") == "61 Cyg B"
    assert FETCH.normalize_target("61 Cyg A") == "61 Cyg A"
    assert FETCH.normalize_target("61CygA") == "61 Cyg A"
    assert FETCH.normalize_target("61CygB") == "61 Cyg B"
    assert FETCH.normalize_target("HD201091") == "61 Cyg A"
    assert FETCH.normalize_target("HD201092") == "61 Cyg B"
    assert FETCH.normalize_target("other star") is None


def test_fixed_width_vizier_rows_preserve_epoch_velocity_error_and_instrument():
    line = f"{'61 Cyg B':<8} {2457000.123:11.3f} {125.67:9.2f} {0.45:5.2f} {'APF':<10}"
    rows = FETCH.parse_fixed_width(line.encode("ascii"))
    assert rows == [{
        "star": "61 Cyg B",
        "target_label_raw": "61 Cyg B",
        "jd": 2457000.123,
        "rv_m_s_as_published": 125.67,
        "rv_error_m_s": 0.45,
        "instrument": "APF",
    }]


def test_tsv_parser_accepts_b_only_table3_and_does_not_require_a_paired_star():
    payload = (
        "# VizieR response metadata\n"
        "#Coosys\tJ2000:\teq_F\n"
        "#Star\tJD\tRVel\te_RVel\tInst\n"
        "61 Cyg B\t2457000.123\t125.67\t0.45\tAPF\n"
    )
    rows = FETCH.parse_tsv(payload)
    assert len(rows) == 1
    assert rows[0]["star"] == "61 Cyg B"
    assert rows[0]["instrument"] == "APF"
