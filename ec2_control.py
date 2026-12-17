#!/usr/bin/env python3
"""Start, stop, or check the status of an EC2 instance.

Usage:
    python ec2_control.py status --instance-id i-0123456789abcdef0 --region us-east-1
    python ec2_control.py start  --instance-id i-... --region us-east-1
    python ec2_control.py stop   --instance-id i-... --region us-east-1
    python ec2_control.py start  --instance-id i-... --dry-run   # permission check only

Credentials come from the default boto3 chain (env vars, shared credentials file, etc.).
Required IAM permissions: ec2:DescribeInstances, ec2:StartInstances, ec2:StopInstances.
"""
import argparse
import sys

import boto3
from botocore.exceptions import ClientError, NoCredentialsError


def get_instance(ec2, instance_id):
    resp = ec2.describe_instances(InstanceIds=[instance_id])
    return resp["Reservations"][0]["Instances"][0]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["start", "stop", "status"])
    p.add_argument("--instance-id", required=True)
    p.add_argument("--region", default=None, help="AWS region (default: from your AWS config)")
    p.add_argument("--dry-run", action="store_true", help="Only check permissions; change nothing")
    args = p.parse_args()

    ec2 = boto3.client("ec2", region_name=args.region)
    iid = args.instance_id

    try:
        inst = get_instance(ec2, iid)
        state = inst["State"]["Name"]
        print(f"{iid}: {state}")
        if args.action == "status":
            return 0

        if args.action == "start":
            if state in ("running", "pending"):
                print("Already running/starting; nothing to do.")
                return 0
            try:
                ec2.start_instances(InstanceIds=[iid], DryRun=args.dry_run)
            except ClientError as e:
                if e.response["Error"]["Code"] == "DryRunOperation":
                    print("Dry run OK: you have permission to start this instance.")
                    return 0
                raise
            print("Starting... waiting for 'running'")
            ec2.get_waiter("instance_running").wait(InstanceIds=[iid])
            inst = get_instance(ec2, iid)
            print(f"Running. Public IP: {inst.get('PublicIpAddress', 'none')}")

        else:  # stop
            if state in ("stopped", "stopping"):
                print("Already stopped/stopping; nothing to do.")
                return 0
            try:
                ec2.stop_instances(InstanceIds=[iid], DryRun=args.dry_run)
            except ClientError as e:
                if e.response["Error"]["Code"] == "DryRunOperation":
                    print("Dry run OK: you have permission to stop this instance.")
                    return 0
                raise
            print("Stopping... waiting for 'stopped'")
            ec2.get_waiter("instance_stopped").wait(InstanceIds=[iid])
            print("Stopped.")
        return 0

    except NoCredentialsError:
        print("No AWS credentials found.", file=sys.stderr)
    except ClientError as e:
        code = e.response["Error"]["Code"]
        msg = e.response["Error"]["Message"]
        if code in ("UnauthorizedOperation", "AuthFailure"):
            print(f"Permission problem ({code}): {msg}\nCheck the IAM policy allows the EC2 actions above.", file=sys.stderr)
        else:
            print(f"AWS error ({code}): {msg}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
