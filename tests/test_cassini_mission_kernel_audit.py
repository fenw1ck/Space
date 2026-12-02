import unittest

from tools.audit_cassini_mission_kernel_archive import (
    assignment,
    expand_path,
    is_selected_spk,
    kernel_family,
    parse_meta_kernel,
    spk_family,
)


class CassiniMissionKernelAuditTests(unittest.TestCase):
    def test_assignment_preserves_order(self):
        text = "PATH_SYMBOLS = ( 'KERNELS' 'DATA' )\nPATH_VALUES = ( 'kernels' 'data' )"
        self.assertEqual(assignment(text, "PATH_SYMBOLS"), ["KERNELS", "DATA"])
        self.assertEqual(assignment(text, "PATH_VALUES"), ["kernels", "data"])

    def test_parse_and_expand_meta_kernel(self):
        raw = b"""KPL/MK
PATH_SYMBOLS = ( 'SPK' )
PATH_VALUES = ( 'data/spk' )
KERNELS_TO_LOAD = (
  '$SPK/co_cruise.bsp'
  '$SPK/170101RU_SCPSE.bsp'
)
"""
        entries, symbols = parse_meta_kernel(raw)
        self.assertEqual(entries, ["$SPK/co_cruise.bsp", "$SPK/170101RU_SCPSE.bsp"])
        self.assertEqual(expand_path(entries[0], symbols), "data/spk/co_cruise.bsp")

    def test_unresolved_symbol_fails(self):
        with self.assertRaises(ValueError):
            expand_path("$UNKNOWN/file.bsp", {})

    def test_kernel_families(self):
        self.assertEqual(kernel_family("naif0012.tls"), "LSK")
        self.assertEqual(kernel_family("cas_v50.tf"), "FK")
        self.assertEqual(kernel_family("cas_iss_v10.ti"), "IK")
        self.assertEqual(kernel_family("cas00172.tsc"), "SCLK")
        self.assertEqual(kernel_family("cas_2017_v05.bc"), "CK")
        self.assertEqual(kernel_family("cas_2017_v05.bsp"), "SPK")

    def test_selects_spacecraft_and_cruise_spks_only(self):
        self.assertTrue(is_selected_spk("170101RU_SCPSE.bsp"))
        self.assertTrue(is_selected_spk("co_1997288_97318_launch_v1.bsp"))
        self.assertFalse(is_selected_spk("satellite_ephemeris.bsp"))
        self.assertFalse(is_selected_spk("cas_iss_v10.ti"))

    def test_spk_family(self):
        self.assertEqual(spk_family("co_cruise.bsp"), "cruise")
        self.assertEqual(spk_family("170101RU_SCPSE.bsp"), "RU")
        self.assertEqual(spk_family("170101R_SCPSE.bsp"), "R")


if __name__ == "__main__":
    unittest.main()
