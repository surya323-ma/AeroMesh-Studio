import numpy as np

from pipeline import runner
from pipeline.render_lib import look_at


def test_stage_weights_sum_to_one():
    for render in (True, False):
        assert abs(sum(s.weight for s in runner.stages_for(render)) - 1) < 1e-9
    assert [s.key for s in runner.stages_for(False)][-1] == "mesh"


def test_look_at_is_rotation():
    R, t = look_at(np.array([1., 2., 3.]), np.zeros(3), np.array([0., 0., 1.]))
    assert np.allclose(R @ R.T, np.eye(3), atol=1e-9) and np.isclose(np.linalg.det(R), 1)
