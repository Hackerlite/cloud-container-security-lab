# Cloud & Container Security Lab

Hands-on security lab: containers, cloud identity (IAM), log analysis with Python, and keeping secrets out of Git.

## What's inside

| Folder | What it shows |
|---|---|
| [`docker/`](docker/) | A small web app container built to run as a **non-root user** |
| [`log-parser/`](log-parser/) | A Python script that finds the top sources of failed SSH logins |
| [`iam/`](iam/) | An AWS IAM role that can read **one** S3 bucket only (least privilege), plus a "bad" example for comparison |
| [`cloudtrail/`](cloudtrail/) | A Python script that reads a CloudTrail (cloud audit) log and flags attacker actions |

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

### Breaking isolation with `--privileged` (tested on Kali)

```
docker run --rm --privileged python:3.12-alpine ls /dev | wc -l     # 157 device entries
docker run --rm --privileged python:3.12-alpine ls /dev | grep sd   # the host's disk: sda, sda1 ...
docker run --rm --privileged python:3.12-alpine sh -c 'mkdir /h && mount /dev/sda1 /h && ls /h/root/webapp'
```

What became reachable:
- The container could see **the host's devices** – 157 entries in `/dev`, including the host's hard disk (`sda`) and its partition (`sda1`). A normal container only gets a small, safe set of devices.
- The host's partition `/dev/sda1` could be **mounted inside the container**, and the host's own `webapp` folder (Dockerfile, index.html) was listed from inside it. (A read-only mount was refused only because the disk was busy; a normal mount worked.)
- In other words: `--privileged` + root in the container ≈ root on the host. The container wall is gone.

Fix: never use `--privileged` for apps. If one specific ability is needed, grant only that (`--cap-add` / `--device`), and run as a non-root user.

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

## 4. Cloud audit logging – finding an attack in CloudTrail

CloudTrail is AWS's audit log: every API call is recorded with **who** (`userIdentity`), **what** (`eventName`), **when** (`eventTime`) and **where from** (`sourceIPAddress`). It is the first thing to enable in any cloud account.

> Note: no live AWS account was used. `cloudtrail/cloudtrail_sample.json` is a practice log in the real CloudTrail format (10 events).

`cloudtrail/cloudtrail.py` loads the JSON and flags any event on a watch-list of attacker actions:

```
cd cloudtrail
python cloudtrail.py
```

```
ALERTS:
2026-12-16T23:44:02Z 203.0.113.50 admin CreateUser
2026-12-16T23:44:30Z 203.0.113.50 admin AttachUserPolicy
2026-12-16T23:46:15Z 203.0.113.50 admin PutBucketPolicy
2026-12-16T23:47:50Z 203.0.113.50 admin StopLogging
```

The story in the log (one IP, six minutes, midnight):

| Time | Event | Meaning |
|---|---|---|
| 23:41–23:42 | ConsoleLogin ×3 (2 Failure, then Success) | Admin password guessed |
| 23:44 | CreateUser `backup-svc` | Backdoor account |
| 23:44 | AttachUserPolicy `AdministratorAccess` | Backdoor gets full power |
| 23:46 | PutBucketPolicy (`Principal "*"`) | `company-reports` bucket made public |
| 23:47 | StopLogging | Audit log switched off to hide what comes next |

Lessons learned:
- **StopLogging / DeleteTrail is the top alert** – it is the cloud version of Windows Event 1102 (audit log cleared).
- A single rule such as "5+ failed logins" would have **missed** this attack (only 2 failures). Combine signals: odd hour, unknown IP, and admin actions right after login.
- The same IP `203.0.113.50` also appears in the SSH `auth.log` – linking events across different logs (**correlation**) shows one attacker hitting two systems.

## Secrets hygiene

- `.gitignore` blocks `.env`, `*.key`, `*.pem`, `passwords.txt` and Terraform state files from ever being committed.
- If a secret is ever pushed: **revoke it first**, then clean the history, then check the logs for misuse.
