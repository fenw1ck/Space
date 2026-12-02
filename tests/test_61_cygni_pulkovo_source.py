import tempfile
import unittest
from pathlib import Path

from tools.audit_61_cygni_pulkovo_source import (
    angular_difference,
    parse_position_table,
    weighted_mean,
)


class PulkovoSourceAuditTests(unittest.TestCase):
    def test_parse_position_table_filters_pair_and_parses_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "table.dat"
            path.write_text(
                "21069+3845 AB 14636 2014.542 3 152.3278 31.5384 "
                "0.0096 0.0083 0.0056 0.0045\n"
                "21068+3845 AB 14635 2014.542 3 100.0000 10.0000 "
                "0.0100 0.0100 0.0100 0.0100\n",
                encoding="utf-8",
            )
            rows = parse_position_table(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["epoch"], 2014.542)
        self.assertEqual(rows[0]["n"], 3)
        self.assertAlmostEqual(rows[0]["rho_arcsec"], 31.5384)

    def test_inverse_variance_weighted_mean(self):
        mean, error, weights = weighted_mean(
            __import__("numpy").array([10.0, 12.0]),
            __import__("numpy").array([1.0, 2.0]),
        )
        self.assertAlmostEqual(mean, 10.4)
        self.assertAlmostEqual(error, (1.0 / 1.25) ** 0.5)
        self.assertEqual(len(weights), 2)

    def test_position_angle_difference_wraps(self):
        self.assertAlmostEqual(angular_difference(1.0, 359.0), 2.0)
        self.assertAlmostEqual(angular_difference(359.0, 1.0), -2.0)


if __name__ == "__main__":
    unittest.main()
