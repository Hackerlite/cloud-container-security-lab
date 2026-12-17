import json

# Events an attacker uses - any of these should be checked
risky = ["StopLogging", "DeleteTrail", "CreateUser",
         "AttachUserPolicy", "PutBucketPolicy"]

with open("cloudtrail_sample.json") as f:
    data = json.load(f)

print("ALERTS:")
for e in data["Records"]:
    if e["eventName"] in risky:
        who = e["userIdentity"].get("userName", "-")
        print(e["eventTime"], e["sourceIPAddress"], who, e["eventName"])
