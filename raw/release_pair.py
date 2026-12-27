"""Select two stable Blood Linux x86-64 releases from GitHub release metadata."""
import json
import re
import sys

TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def select(releases):
    stable = {}
    for release in releases:
        match = TAG.fullmatch(release["tag_name"])
        if match and not release["draft"] and not release["prerelease"]:
            stable[tuple(map(int, match.groups()))] = release
    if len(stable) < 2:
        raise ValueError("Need two stable versions in the release list")
    pair = {}
    for key, number in zip(("old", "new"), sorted(stable)[-2:]):
        release = stable[number]
        tag = release["tag_name"]
        name = f"blood-{tag[1:]}-linux-x86_64.tar.gz"
        matches = [asset for asset in release["assets"] if asset["name"] == name]
        if len(matches) != 1:
            raise ValueError(f"Expected one {name}")
        digest = matches[0].get("digest") or ""
        if not re.fullmatch("sha256:[a-f0-9]{64}", digest):
            raise ValueError(f"No valid SHA-256 for {name}")
        pair[key] = tag
        pair[key + "_sha"] = digest[7:]
        pair[key + "_url"] = f"https://github.com/anomalyco/blood/releases/download/{tag}/{name}"
    return pair


if __name__ == "__main__":
    for k, v in select(json.load(sys.stdin)).items():
        print(f"{k}={v}")
