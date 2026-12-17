"""Streamlit UI to start/stop one EC2 instance, found by its private IP.

Run:  streamlit run app.py
Credentials come from the default boto3 chain. Needs ec2:DescribeInstances,
ec2:StartInstances, ec2:StopInstances.
"""
import os

import boto3
import streamlit as st
from botocore.exceptions import ClientError, NoCredentialsError

st.set_page_config(page_title="EC2 Control", page_icon="🖥️")
st.title("🖥️ EC2 Instance Control")

ICONS = {"running": "🟢", "stopped": "🔴", "pending": "🟡", "stopping": "🟠"}

with st.sidebar:
    st.header("Target")
    private_ip = st.text_input("Private IP", value=os.environ.get("EC2_PRIVATE_IP", "172.30.16.184"))
    region = st.text_input("Region", value=os.environ.get("AWS_REGION", "us-west-2"))


def explain(e):
    if isinstance(e, NoCredentialsError):
        return "No AWS credentials found."
    if isinstance(e, ClientError):
        return f"AWS error ({e.response['Error']['Code']}): {e.response['Error']['Message']}"
    return str(e)


ec2 = boto3.client("ec2", region_name=region)


def find_instance():
    res = ec2.describe_instances(Filters=[{"Name": "private-ip-address", "Values": [private_ip]}])["Reservations"]
    return res[0]["Instances"][0] if res else None


if "msg" in st.session_state:
    st.success(st.session_state.pop("msg"))

try:
    inst = find_instance()
except Exception as e:  # noqa: BLE001
    st.error(explain(e))
    st.stop()

if not inst:
    st.error(f"No instance with private IP {private_ip} in {region}.")
    st.stop()

iid = inst["InstanceId"]
state = inst["State"]["Name"]
name = next((t["Value"] for t in inst.get("Tags", []) if t["Key"] == "Name"), "—")

st.subheader(name)
st.caption(f"{iid} · {inst['InstanceType']} · private {private_ip} · public {inst.get('PublicIpAddress', '—')}")
st.metric("State", f"{ICONS.get(state, '⚪')} {state}")

c1, c2, c3 = st.columns(3)
start = c1.button("▶️ Start", disabled=state != "stopped", use_container_width=True, type="primary")
stop = c2.button("⏹️ Stop", disabled=state != "running", use_container_width=True)
c3.button("🔄 Refresh", use_container_width=True)

if state in ("pending", "stopping"):
    st.warning(f"Instance is {state}. Click Refresh to update.")

try:
    if start:
        ec2.start_instances(InstanceIds=[iid])
        with st.spinner("Starting… waiting for 'running'"):
            ec2.get_waiter("instance_running").wait(InstanceIds=[iid])
        st.session_state["msg"] = f"{name} is running."
        st.rerun()
    if stop:
        ec2.stop_instances(InstanceIds=[iid])
        with st.spinner("Stopping… waiting for 'stopped'"):
            ec2.get_waiter("instance_stopped").wait(InstanceIds=[iid])
        st.session_state["msg"] = f"{name} is stopped."
        st.rerun()
except Exception as e:  # noqa: BLE001
    st.error(explain(e))
