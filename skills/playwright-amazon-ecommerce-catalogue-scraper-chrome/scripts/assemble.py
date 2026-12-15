import re, sys, base64, gzip, hashlib
sha, files, parts = sys.argv[1], sys.argv[2:], {}
for f in files:
    for i, b in re.findall(r"ECX1:(\d+):([A-Za-z0-9_=-]*):END", open(f, errors="ignore").read()): parts[int(i)] = b
b64 = "".join(parts[i] for i in sorted(parts))
assert hashlib.sha256(b64.encode()).hexdigest() == sha, f"hash mismatch: have slices {sorted(parts)} - re-fetch the missing or cut one"
open("run.json", "wb").write(gzip.decompress(base64.urlsafe_b64decode(b64)))
print("run.json written,", len(parts), "slices")
