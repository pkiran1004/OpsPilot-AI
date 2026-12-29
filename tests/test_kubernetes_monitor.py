import pytest

from backend.kubernetes_monitor import classify_pod


@pytest.mark.parametrize(
    "phase, ready, reason, previous, expected",
    [
        ("Running", True, None, None, "NORMAL"),

        ("Pending", False, None, None, "WARNING"),

        (
            "Running",
            False,
            "CrashLoopBackOff",
            None,
            "CRITICAL"
        ),

        (
            "Pending",
            False,
            "ImagePullBackOff",
            None,
            "CRITICAL"
        ),

        (
            "Failed",
            False,
            "OOMKilled",
            None,
            "CRITICAL"
        ),

        (
            "Running",
            True,
            None,
            "OOMKilled",
            "WARNING"
        )
    ]
)
def test_pod_health(
    phase,
    ready,
    reason,
    previous,
    expected
):

    containers = [{
        "name": "test-container",
        "reason": reason,
        "last_reason": previous
    }]

    result = classify_pod(
        phase,
        ready,
        containers
    )

    assert result["health_status"] == expected