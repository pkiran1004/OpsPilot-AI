import json
import os
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import boto3
from botocore.config import Config

from backend.config import PROJECT_NAME, PROJECT_VERSION


class AWSConfigurationError(RuntimeError):
    pass


def aws_mode():
    return os.getenv(
        "OPSPILOT_AWS_MODE", "disabled"
    ).strip().lower()


def aws_region():
    return os.getenv(
        "OPSPILOT_AWS_REGION", "ap-south-1"
    ).strip()


def get_session():
    profile = os.getenv("AWS_PROFILE", "").strip()

    return boto3.Session(
        profile_name=profile or None,
        region_name=aws_region()
    )


def client_config():
    return Config(
        connect_timeout=3,
        read_timeout=5,
        retries={
            "mode": "standard",
            "total_max_attempts": 2
        }
    )


def cpu_health(cpu):
    if cpu is None:
        return "UNKNOWN"

    if cpu >= 90:
        return "CRITICAL"

    if cpu >= 70:
        return "WARNING"

    return "NORMAL"


def get_cpu_metric(cloudwatch, instance_id, now):
    response = cloudwatch.get_metric_statistics(
        Namespace="AWS/EC2",
        MetricName="CPUUtilization",
        Dimensions=[
            {
                "Name": "InstanceId",
                "Value": instance_id
            }
        ],
        StartTime=now - timedelta(minutes=30),
        EndTime=now,
        Period=300,
        Statistics=["Average"]
    )

    points = response.get("Datapoints", [])

    if not points:
        return None

    latest = max(
        points,
        key=lambda item: item["Timestamp"]
    )

    return round(latest["Average"], 2)


def summarize(instances):
    return {
        "total_instances": len(instances),

        "running_instances": sum(
            i["state"] == "running"
            for i in instances
        ),

        "stopped_instances": sum(
            i["state"] == "stopped"
            for i in instances
        ),

        "warning_instances": sum(
            i["health_status"] == "WARNING"
            for i in instances
        ),

        "critical_instances": sum(
            i["health_status"] == "CRITICAL"
            for i in instances
        ),

        "unknown_instances": sum(
            i["health_status"] == "UNKNOWN"
            for i in instances
        )
    }


def collect_live_report(ec2, cloudwatch, region):
    instances = []
    now = datetime.now(timezone.utc)

    paginator = ec2.get_paginator(
        "describe_instances"
    )

    pages = paginator.paginate(
        Filters=[
            {
                "Name": "tag:Project",
                "Values": ["OpsPilot"]
            },
            {
                "Name": "instance-state-name",
                "Values": [
                    "running",
                    "stopped",
                    "pending",
                    "stopping"
                ]
            }
        ],
        PaginationConfig={
            "PageSize": 20
        }
    )

    capped = False

    for page_number, page in enumerate(pages):
        if page_number >= 3:
            capped = True
            break

        for reservation in page.get(
            "Reservations", []
        ):
            for instance in reservation.get(
                "Instances", []
            ):
                if len(instances) >= 10:
                    capped = True
                    break

                instance_id = instance["InstanceId"]

                state = instance["State"]["Name"]

                cpu = None

                if state == "running":
                    cpu = get_cpu_metric(
                        cloudwatch,
                        instance_id,
                        now
                    )

                    health = cpu_health(cpu)

                elif state == "stopped":
                    health = "STOPPED"

                else:
                    health = "TRANSITIONAL"

                instances.append({
                    "instance_id": instance_id,
                    "instance_type": instance.get(
                        "InstanceType", "unknown"
                    ),
                    "state": state,
                    "cpu_usage_percent": cpu,
                    "health_status": health
                })

            if capped:
                break

        if capped:
            break

    return {
        "application": PROJECT_NAME,
        "mode": "live",
        "region": region,
        "generated_at": now.isoformat(),
        "summary": summarize(instances),
        "instances": instances,
        "capped": capped,
        "limitations": [
            "Only instances tagged Project=OpsPilot",
            "Maximum 10 instances per report",
            "CPU metrics are not full EC2 health checks"
        ]
    }


def demo_report():
    instances = [
        {
            "instance_id": "demo-instance-01",
            "instance_type": "demo",
            "state": "running",
            "cpu_usage_percent": 25.4,
            "health_status": "NORMAL"
        },
        {
            "instance_id": "demo-instance-02",
            "instance_type": "demo",
            "state": "running",
            "cpu_usage_percent": 82.1,
            "health_status": "WARNING"
        },
        {
            "instance_id": "demo-instance-03",
            "instance_type": "demo",
            "state": "stopped",
            "cpu_usage_percent": None,
            "health_status": "STOPPED"
        }
    ]

    return {
        "application": PROJECT_NAME,
        "mode": "demo",
        "region": aws_region(),
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": summarize(instances),
        "instances": instances,
        "capped": False,
        "limitations": [
            "Simulated data only. No AWS requests made."
        ]
    }


def get_aws_report():
    mode = aws_mode()

    if mode == "demo":
        return demo_report()

    if mode != "live":
        raise AWSConfigurationError(
            "AWS integration is disabled"
        )

    session = get_session()

    ec2 = session.client(
        "ec2",
        config=client_config()
    )

    cloudwatch = session.client(
        "cloudwatch",
        config=client_config()
    )

    return collect_live_report(
        ec2,
        cloudwatch,
        aws_region()
    )


def upload_summary(s3, bucket, owner, report):
    if report["mode"] != "live":
        raise AWSConfigurationError(
            "Only live AWS reports can be uploaded"
        )

    if not bucket or not re.fullmatch(
        r"\d{12}", owner
    ):
        raise AWSConfigurationError(
            "S3 bucket or owner is not configured"
        )

    sanitized = {
        "application": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "mode": "live",
        "region": report["region"],
        "generated_at": report["generated_at"],
        "summary": report["summary"],
        "capped": report["capped"]
    }

    key = f"opspilot/reports/{uuid4().hex}.json"

    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(
            sanitized, indent=2
        ).encode("utf-8"),
        ContentType="application/json",
        ServerSideEncryption="AES256",
        ExpectedBucketOwner=owner
    )

    return {
        "status": "SUCCESS",
        "bucket": bucket,
        "object_key": key,
        "encryption": "SSE-S3"
    }


def archive_aws_report():
    if aws_mode() != "live":
        raise AWSConfigurationError(
            "S3 upload requires live AWS mode"
        )

    bucket = os.getenv(
        "OPSPILOT_AWS_BUCKET", ""
    ).strip()

    owner = os.getenv(
        "OPSPILOT_AWS_BUCKET_OWNER", ""
    ).strip()

    report = get_aws_report()

    s3 = get_session().client(
        "s3",
        config=client_config()
    )

    return upload_summary(
        s3,
        bucket,
        owner,
        report
    )