# Week 7 – Cloud & Container Security

Hands-on work from Week 7 of my cybersecurity learning plan: containers, cloud identity (IAM), log analysis with Python, and keeping secrets out of Git.

## What's inside

| Folder | What it shows |
|---|---|
| [`docker/`](docker/) | A small web app container built to run as a **non-root user** |
| [`log-parser/`](log-parser/) | A Python script that finds the top sources of failed SSH logins |
| [`iam/`](iam/) | An AWS IAM role that can read **one** S3 bucket only (least privilege), plus a "bad" example for comparison |

## 1. Docker – non-root web container

`docker/Dockerfile` builds a tiny Python web server on Alpine Linux.

Security points:
- **Runs as `appuser`, not root.** If the app is hacked, the attacker does not get root inside the container.
- Uses port **8080** – ports below 1024 need root, so a non-root app uses a high port.
- Pinned base image tag (`python:3.12-alpine`) instead of `latest`, so builds are repeatable.

Build and run (on a machine with Docker):

```
cd docker
docker build -t mywebapp:v2 .
docker run -d -p 8080:8080 --name web2 mywebapp:v2
curl http://localhost:8080
```

Lessons learned:
- Every Dockerfile line is a **layer**. A secret deleted in a later layer still exists in the earlier one (`docker history` shows it). Never put secrets in images.
- `--privileged` gives a container access to the host's devices (it could see the host disks) – avoid it.

## 2. Log parser – failed SSH logins

`log-parser/Pass.py` reads `auth.log` (practice data) and counts **"Failed password"** lines per source IP.

```
cd log-parser
python Pass.py
```

Output: the top 5 IP addresses with the most failed logins.

Analyst note: one IP in the sample log fails 6 times and then **succeeds** as `admin` – a brute-force attack that worked. Counting failures is step one; the next improvement is to flag any IP that failed and then logged in.

## 3. IAM – least-privilege role

See [`iam/README.md`](iam/README.md) for the full write-up.

- `trust-policy.json` – **who** can use the role (EC2 instances only).
- `permission-policy.json` – **what** the role can do: list and read the `company-reports` bucket, nothing else.
- `bad-policy-example.json` – `s3:*` on `*`: every action on every bucket. Shown as what **not** to do.

## Secrets hygiene

- `.gitignore` blocks `.env`, `*.key`, `*.pem`, `passwords.txt` and Terraform state files from ever being committed.
- If a secret is ever pushed: **revoke it first**, then clean the history, then check the logs for misuse.
