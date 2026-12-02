import numpy as np
import pytest
from tools.joint_gaia_likelihood import (
    build_joint_source_covariance, transform_joint_covariance,
    inflate_covariance_once, gaussian_log_likelihood, scenario_set,
)

def cov(scales):
    return np.diag(np.asarray(scales, dtype=float)**2)

def test_zero_cross_source_transform():
    a, b = cov([1,2,3,4,5]), cov([2,3,4,5,6])
    result = transform_joint_covariance(build_joint_source_covariance(a,b))
    assert np.allclose(result, np.diag([5,13,16,25,25,36]))

@pytest.mark.parametrize("scenario", scenario_set(), ids=lambda x: x.name)
def test_scenarios_are_positive_definite(scenario):
    a, b = cov([1,2,3,4,5]), cov([2,3,4,5,6])
    joint = build_joint_source_covariance(a,b,scenario.standardized_cross_source)
    transformed = transform_joint_covariance(joint)
    assert np.linalg.eigvalsh(joint).min() > 0
    assert np.linalg.eigvalsh(transformed).min() > 0

def test_rejects_invalid_cross_source_matrix():
    a = cov([1,2,3,4,5])
    with pytest.raises(ValueError, match="spectral norm"):
        build_joint_source_covariance(a,a,np.eye(5))

def test_inflation_is_once_and_scales_variance():
    c = cov([1,2,3,4,5])
    inflated = inflate_covariance_once(c,1.37)
    assert np.allclose(inflated,c*1.37**2)
    with pytest.raises(ValueError,match="twice"):
        inflate_covariance_once(inflated,1.37,already_inflated=True)

def test_normalized_gaussian_likelihood():
    c = cov([1,2,3])
    value = gaussian_log_likelihood(np.zeros(3),c)
    expected = -0.5*(np.linalg.slogdet(c)[1]+3*np.log(2*np.pi))
    assert value == pytest.approx(expected)
