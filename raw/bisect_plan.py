"""Find the first revision where a callback changes from old to new.

Offline helper for ordered git revision IDs. The caller supplies the ordered
IDs and a probe callback. The helper checks both endpoints, halves the range
and stops on any unknown or failed probe result. It runs no git commands and
writes nothing. Standard library only.
"""
from dataclasses import dataclass


class BisectError(ValueError):
    """Invalid revision plan or indeterminate probe result."""


@dataclass(frozen=True)
class Transition:
    """First new revision, the old revision before it and the probe count."""

    index: int
    revision: str
    previous: str
    probes: int

    def as_dict(self):
        return {"index": self.index, "revision": self.revision,
                "previous": self.previous, "probes": self.probes}


def validate_revisions(revisions):
    """Return the revision IDs as a list, or raise BisectError."""
    if isinstance(revisions, (str, bytes)):
        raise BisectError("revisions must be an ordered sequence of revision IDs, not one string")
    try:
        items = list(revisions)
    except TypeError:
        raise BisectError("revisions must be an ordered sequence of revision IDs") from None
    if not items:
        raise BisectError("revisions must not be empty")
    seen = set()
    for index, item in enumerate(items):
        if not isinstance(item, str) or not item or any(ch.isspace() for ch in item):
            raise BisectError(f"revision at index {index} must be a non-empty ID without spaces")
        if item in seen:
            raise BisectError(f"duplicate revision ID at index {index}: {item}")
        seen.add(item)
    return items


def ask(probe, revision, calls):
    calls.append(revision)
    try:
        result = probe(revision)
    except BisectError:
        raise
    except Exception as exc:
        raise BisectError(
            f"probe failed for {revision} after {len(calls)} probe(s): {exc}") from exc
    if not isinstance(result, bool):
        raise BisectError(
            f"probe returned {result!r} for {revision}; expected True or False")
    return result


def find_transition(revisions, probe):
    """Return the first revision in `revisions` (old to new) where probe is True.

    `revisions` is an ordered sequence of unique revision IDs, oldest first.
    `probe(sha)` returns False for an old revision, True for a new revision.
    Any other return value, or a probe that raises, aborts with BisectError.
    The first revision must probe old and the last must probe new; otherwise
    there is no transition in the range and BisectError is raised.

    Returns a Transition with the index of the first new revision, its ID,
    the last old revision before it and the number of probe calls.
    """
    items = validate_revisions(revisions)
    if not callable(probe):
        raise BisectError("probe must be callable")
    calls = []
    if ask(probe, items[0], calls):
        raise BisectError(
            f"first revision {items[0]} is already new; no transition in this range")
    if len(items) == 1:
        raise BisectError(
            f"last revision {items[0]} is still old; no transition in this range")
    if not ask(probe, items[-1], calls):
        raise BisectError(
            f"last revision {items[-1]} is still old; no transition in this range")
    lo, hi = 0, len(items) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ask(probe, items[mid], calls):
            hi = mid
        else:
            lo = mid
    return Transition(index=hi, revision=items[hi], previous=items[lo],
                      probes=len(calls))
