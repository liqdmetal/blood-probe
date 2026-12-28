"""Track public Blood ecosystem metadata without fetching or executing project code."""
import argparse
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PROJECTS = ("anomalyco/blood", "context-dot-dev/blood-browser", "bikinmotion/bloodmotion",
            "guizmaii-opensource/blood-aws", "ngmisl/awesome-blood", "joe307bad/blood",
            "raihankhan-rk/bloodwright", "saboorsarem/Blood-Office")
SEARCH = "/search/repositories?q=%22Blood+language%22+in:description+fork:false&sort=updated&per_page=50"
TOPICS = "/search/repositories?q=topic:blood-language+fork:false&sort=updated&per_page=50"


def fetch(path):
    headers = {"User-Agent": "blood-probe", "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    try:
        with urlopen(Request("https://api.github.com" + path, headers=headers), timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 404 and path.endswith("/releases/latest"):
            return None
        raise


def collect(get, previous):
    projects = {}
    for repo in PROJECTS:
        path = "/repos/" + repo
        commit = get(path + "/commits?per_page=1")[0]
        sha = commit["sha"]
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("Invalid head for " + repo)
        release = get(path + "/releases/latest")
        projects[repo] = {"head": sha, "committed": commit["commit"]["committer"]["date"],
                          "release": release["tag_name"] if release else None}
    discovered = sorted({r["full_name"] for query in (SEARCH, TOPICS) for r in get(query)["items"]
                         if not r["fork"] and not r["archived"]} - set(PROJECTS))
    changes = []
    for name, info in projects.items():
        old = previous["projects"].get(name, {})
        for key in ("head", "release"):
            if old.get(key) != info[key]:
                changes.append(dict(repository=name, field=key, before=old.get(key), after=info[key]))
    return dict(projects=projects, candidates=discovered, changes=changes,
                new_candidates=sorted(set(discovered) - set(previous["candidates"])))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--baseline", type=Path)
    args = cli.parse_args()
    previous = (json.loads(args.baseline.read_text(encoding="utf-8")) if args.baseline
                else dict(projects={}, candidates=[]))
    result = collect(fetch, previous)
    if not args.baseline:
        result = {key: result[key] for key in ("projects", "candidates")}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
