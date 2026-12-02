import unittest

from tools.validate_cassini_kernel_dependencies import merge_intervals, matrix_metrics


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


if __name__ == "__main__":
    unittest.main()
