import unittest

from tools.validate_cassini_kernel_dependencies import (
    matrix_metrics,
    merge_intervals,
    unpack_ckgp_result,
)


class CassiniDependencyValidationTests(unittest.TestCase):
    def test_merge_intervals(self):
        self.assertEqual(
            merge_intervals([(1.0, 2.0), (1.5, 3.0), (4.0, 5.0)]),
            [(1.0, 3.0), (4.0, 5.0)],
        )

    def test_rotation_metrics(self):
        import numpy as np
        result = matrix_metrics(np.eye(3))
        self.assertTrue(result["finite"])
        self.assertAlmostEqual(result["determinant"], 1.0)
        self.assertAlmostEqual(result["orthogonality_error_frobenius"], 0.0)

    def test_ckgp_found_result_shape(self):
        import numpy as np
        matrix, clock_out, found = unpack_ckgp_result((np.eye(3), 123.5, True))
        self.assertTrue(np.array_equal(matrix, np.eye(3)))
        self.assertEqual(clock_out, 123.5)
        self.assertTrue(found)

    def test_ckgp_not_found_result_shape(self):
        import numpy as np
        matrix, clock_out, found = unpack_ckgp_result((np.eye(3), 123.5))
        self.assertTrue(np.array_equal(matrix, np.eye(3)))
        self.assertEqual(clock_out, 123.5)
        self.assertFalse(found)

    def test_ckgp_rejects_unexpected_result_shape(self):
        with self.assertRaises(ValueError):
            unpack_ckgp_result((1.0,))


if __name__ == "__main__":
    unittest.main()
