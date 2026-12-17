from collections import Counter

counts = Counter()

with open("auth.log") as f:
    for line in f:
        if "Failed password" in line:
            ip = line.split(" from ")[1].split()[0]
            counts[ip] += 1

print("Top failed-login sources:")
for ip, n in counts.most_common(5):
    print(ip, "->", n, "failures")
