import pytest

from backend.cpu_monitor import get_cpu_health
from backend.memory_monitor import get_memory_health
from backend.disk_monitor import get_disk_health


@pytest.mark.parametrize(
    "usage, expected",
    [
        (0, "NORMAL"),
        (50, "NORMAL"),
        (70, "WARNING"),
        (89, "WARNING"),
        (90, "CRITICAL"),
        (100, "CRITICAL")
    ]
)
def test_cpu_health(usage, expected):
    assert get_cpu_health(usage) == expected


@pytest.mark.parametrize(
    "usage, expected",
    [
        (50, "NORMAL"),
        (79, "NORMAL"),
        (80, "WARNING"),
        (89, "WARNING"),
        (90, "CRITICAL"),
        (100, "CRITICAL")
    ]
)
def test_memory_health(usage, expected):
    assert get_memory_health(usage) == expected


@pytest.mark.parametrize(
    "usage, expected",
    [
        (50, "NORMAL"),
        (79, "NORMAL"),
        (80, "WARNING"),
        (90, "CRITICAL"),
        (100, "CRITICAL")
    ]
)
def test_disk_health(usage, expected):
    assert get_disk_health(usage) == expected