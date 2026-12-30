import boto3
import pytest

from datetime import datetime, timezone
from botocore.stub import Stubber, ANY

from backend.aws_monitor import (
    cpu_health,
    get_aws_report,
    collect_live_report,
    AWSConfigurationError
)


def test_cpu_health():
    assert cpu_health(25) == "NORMAL"
    assert cpu_health(75) == "WARNING"
    assert cpu_health(95) == "CRITICAL"
    assert cpu_health(None) == "UNKNOWN"


def test_aws_disabled(monkeypatch):
    monkeypatch.setenv(
        "OPSPILOT_AWS_MODE", "disabled"
    )

    with pytest.raises(AWSConfigurationError):
        get_aws_report()


def test_demo_report(monkeypatch):
    monkeypatch.setenv(
        "OPSPILOT_AWS_MODE", "demo"
    )

    report = get_aws_report()

    assert report["mode"] == "demo"
    assert report["summary"]["total_instances"] == 3


def test_live_ec2_report():
    options = {
        "region_name": "ap-south-1",
        "aws_access_key_id": "testing",
        "aws_secret_access_key": "testing"
    }

    ec2 = boto3.client("ec2", **options)

    cloudwatch = boto3.client(
        "cloudwatch", **options
    )

    with Stubber(ec2) as ec2_stub:
        with Stubber(cloudwatch) as cw_stub:

            ec2_stub.add_response(
                "describe_instances",
                {
                    "Reservations": [{
                        "Instances": [{
                            "InstanceId": "i-0123456789abcdef0",
                            "InstanceType": "t3.micro",
                            "State": {
                                "Code": 16,
                                "Name": "running"
                            }
                        }]
                    }]
                },
                {
                    "Filters": ANY,
                    "MaxResults": 20
                }
            )

            cw_stub.add_response(
                "get_metric_statistics",
                {
                    "Datapoints": [{
                        "Timestamp": datetime.now(
                            timezone.utc
                        ),
                        "Average": 85.5,
                        "Unit": "Percent"
                    }]
                },
                {
                    "Namespace": "AWS/EC2",
                    "MetricName": "CPUUtilization",
                    "Dimensions": ANY,
                    "StartTime": ANY,
                    "EndTime": ANY,
                    "Period": 300,
                    "Statistics": ["Average"]
                }
            )

            report = collect_live_report(
                ec2,
                cloudwatch,
                "ap-south-1"
            )

            assert report["summary"]["total_instances"] == 1
            assert report["instances"][0]["health_status"] == "WARNING"

            ec2_stub.assert_no_pending_responses()
            cw_stub.assert_no_pending_responses()