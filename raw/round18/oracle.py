"""Generate a standalone Blood test sorted by an independent SemVer key."""
import random


def key(tag):
    return tuple((0, int(s)) if s.isdigit() else (1, s) for s in tag.split("."))


rng = random.Random(17)
tags = {"rc.1", "rc.2", "a.1", "b.1", "alpha.2", "alpha.9", "alpha.10"}
for n in range(1, 42):
    for prefix in ("r" * n, "9" * n, "a" + "1" * n, "rc." + "9" * n):
        for suffix in ("", "0", "a", ".0", ".9", ".10", "-x"):
            tags.add(prefix + suffix)
for _ in range(200):
    tags.add(".".join(rng.choices(["a", "b", "-", "1", "10", "999999999", "1a"], k=5)))
print('namespace semver.tests')
print('test "prerelease order against an independent tuple key" {')
print('    let tags: Vec<str> = [')
for tag in sorted(tags, key=key):
    print(f'        "1.2.3-{tag}",')
print('''    ]
    let versions: Vec<semver.Version> = []
    for i in 0u64..tags.len() { versions.push(semver.Version.parse(tags[i])?) }
    for i in 0u64..versions.len() {
        for j in 0u64..versions.len() {
            let expected: Ordering = if i < j { .Less } else if i > j { .Greater } else { .Equal }
            assert versions[i].cmp_precedence(versions[j]) == expected
        }
    }
}''')
