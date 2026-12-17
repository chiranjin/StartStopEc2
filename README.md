# EC2 Control (Streamlit)

Start/stop a single EC2 instance (found by private IP) from a Streamlit UI.

## Files
- `app.py` – Streamlit app (entrypoint)
- `ec2_control.py` – equivalent CLI
- `requirements.txt`, `manifest.json` – for Posit Connect

## Deploy on Posit Connect (Git-backed)
1. Push this repo to GitHub/GitLab.
2. In Connect: Publish → Import from Git → pick the repo/branch (`main`).
3. Content → Vars, set:
   - `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` (and `AWS_SESSION_TOKEN` if temporary)
   - optional: `AWS_REGION` (default `us-west-2`), `EC2_PRIVATE_IP` (default `172.30.16.184`)
4. Connect needs a network route to the EC2 API (`ec2.<region>.amazonaws.com`).

The IAM identity needs `ec2:DescribeInstances`, `ec2:StartInstances`, `ec2:StopInstances`
(scope Start/Stop to the instance ARN).

## Deploy from the CLI instead
    rsconnect deploy manifest --server https://<connect> --api-key <key> manifest.json

## After changing `app.py` or `requirements.txt`
Regenerate the manifest checksums before committing:

    rsconnect write-manifest streamlit --entrypoint app.py --overwrite .

## Run locally
    pip install -r requirements.txt
    streamlit run app.py
