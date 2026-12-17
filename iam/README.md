# IAM Role Scoped to a Single S3 Bucket

**Status:** design write-up. The policies below were written and checked as valid JSON. They were not deployed to a live AWS account.

## 1. Scenario

A web application runs on an EC2 server (a virtual machine in AWS). It needs to **read report files** from one S3 bucket, `company-reports`. It must not be able to read other buckets, and it must not be able to change or delete anything.

## 2. Why a role, not a user with an access key

| | IAM user + permanent access key | IAM role |
|---|---|---|
| Credentials | Long-lived key that must be stored somewhere (often in code or a container image) | Temporary credentials issued automatically by AWS STS (Security Token Service) |
| If stolen | Works until someone notices and revokes it | Expires on its own, usually within hours |
| Secrets in the image or repo | Likely | None needed |

The server **assumes** the role and receives short-lived credentials. Nothing secret is stored in the application, the Dockerfile or the Git repository.

## 3. The two policies

A role always has two parts:

| Policy | Question it answers | File |
|---|---|---|
| Trust policy | **Who** may assume (borrow) the role? | [trust-policy.json](trust-policy.json) |
| Permission policy | **What** may the role do once assumed? | [permission-policy.json](permission-policy.json) |

### 3.1 Trust policy

```json
"Principal": { "Service": "ec2.amazonaws.com" },
"Action": "sts:AssumeRole"
```

Only the EC2 service can assume this role. Users and other services cannot.

### 3.2 Permission policy

| Statement | Action | Resource | Meaning |
|---|---|---|---|
| ListOnlyThisBucket | `s3:ListBucket` | `arn:aws:s3:::company-reports` | See the list of file names in this bucket only |
| ReadFilesOnlyInThisBucket | `s3:GetObject` | `arn:aws:s3:::company-reports/*` | Read (download) files in this bucket only |

Note the two different resource forms:
- `arn:aws:s3:::company-reports` is the **bucket itself**. `ListBucket` acts on the bucket.
- `arn:aws:s3:::company-reports/*` is **every file inside** the bucket. `GetObject` acts on files.

### 3.3 Reading an ARN

An ARN (Amazon Resource Name) is the unique address of a resource:

```
arn : aws : s3 : (region) : (account) : company-reports/*
```

For S3 the region and account fields are empty (hence `:::`) because bucket names are globally unique.

## 4. What the role deliberately cannot do

| Not allowed | Why it matters |
|---|---|
| `s3:PutObject` (upload or overwrite) | A compromised app cannot plant or alter files |
| `s3:DeleteObject` | A compromised app cannot destroy reports |
| `s3:PutBucketPolicy` | A compromised app cannot make the bucket public |
| Any other bucket | A compromise of this app does not expose HR, finance or backup data |

Anything not explicitly allowed is denied by default (implicit deny).

## 5. The insecure version, for comparison

[bad-policy-example.json](bad-policy-example.json):

```json
"Action": "s3:*",
"Resource": "*"
```

This allows **every S3 action on every bucket** in the account: read, write, delete and change bucket policies. If the app were compromised, an attacker could read all data, delete it, or make buckets public.

Two kinds of `*` are often confused:

| Wildcard | Controls | Effect |
|---|---|---|
| `"Principal": "*"` in a bucket policy | **Who** can access | Anyone on the internet: the bucket is public |
| `"Resource": "*"` in a role policy | **Which resources** the role can reach | Every bucket, but still only for whoever holds the role |

## 6. How this would be verified in a real account

1. Use the **IAM Policy Simulator** to confirm that `GetObject` on `company-reports` is allowed, and that `GetObject` on another bucket, `PutObject` and `DeleteObject` are denied.
2. From the EC2 server, run `aws s3 ls s3://company-reports` (should work) and `aws s3 ls s3://some-other-bucket` (should return AccessDenied).
3. Check **CloudTrail**: calls made by the role appear with the role's name in `userIdentity`, so every read is traceable.
4. Keep **Block Public Access** on for the account so that no bucket policy can expose `company-reports`.

## 7. Lessons learned

- Least privilege means the minimum needed for the job: read-only, one bucket.
- Roles remove the need to store long-lived keys in code or container images.
- `*` is the first thing to look for in any IAM review, and its meaning depends on where it appears.
- AWS action names are fixed (`GetObject`, not `ReadObject`); an unknown action makes the policy invalid.
