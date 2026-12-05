import numpy as np
import pytest

from fcs.config import lab, world
from fcs.world import population as P


@pytest.fixture()
def w():
    return world()


@pytest.fixture()
def L():
    return lab()


@pytest.fixture()
def pop(w):
    p = P.Population(cap=200)
    rng = np.random.default_rng(0)
    p.add(w, np.zeros(60, np.int8), 0, rng, veteran=True)
    return p
