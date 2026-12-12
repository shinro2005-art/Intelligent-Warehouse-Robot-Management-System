import copy

import pytest

from warehouse.scenario import DEFAULT_SCENARIO, load_document


@pytest.fixture
def example():
    """A fresh, editable copy of the worked example."""
    return copy.deepcopy(load_document(DEFAULT_SCENARIO))
