"""Release metadata: what's mirrored, and what each release supports.

Reads a small manifest at s3://scigantic-chembl/_MANIFEST.json, regenerated
on every run of the mirror's release-check cron by probing the bucket
directly. That keeps this package in step with the mirror without needing
a new package release every time the mirror gains a ChEMBL version.

The manifest is fetched once per process and cached. If it can't be
fetched (no network, a bucket hiccup), calls fall back to the snapshot
below rather than failing outright: worst case is that the package is only
as fresh as this package version, not broken. Missing AWS credentials are not
a hiccup: nothing else here could work either, so that error is raised.
"""

from __future__ import annotations

import json
import warnings
from contextlib import closing
from dataclasses import dataclass
from typing import Any, cast

from botocore.exceptions import BotoCoreError, ClientError

from .auth import open_object

_MANIFEST_KEY = "_MANIFEST.json"

# Last-known-good snapshot, shipped with this package version. Only used if
# the live manifest can't be fetched.
_FALLBACK_LATEST = "chembl_37"
_FALLBACK_RELEASES = {
    "chembl_37": {
        "raw": True,
        "activities_enriched": True,
        "fingerprints": True,
        "pattern_fingerprints": True,
        "cyp_training": True,
    },
    "chembl_36": {
        "raw": True,
        "activities_enriched": False,
        "fingerprints": False,
        "pattern_fingerprints": False,
        "cyp_training": True,
    },
    "chembl_35": {
        "raw": True,
        "activities_enriched": False,
        "fingerprints": False,
        "pattern_fingerprints": False,
        "cyp_training": True,
    },
}


class UnknownReleaseError(LookupError):
    """Raised when a release isn't mirrored at all."""


class ReleaseCapabilityError(LookupError):
    """Raised when a release doesn't carry the artifact a call asked for."""


@dataclass(frozen=True)
class ReleaseInfo:
    release: str
    raw: bool
    activities_enriched: bool
    fingerprints: bool
    pattern_fingerprints: bool
    cyp_training: bool


_cache: dict[str, Any] | None = None


def _manifest() -> dict[str, Any]:
    global _cache
    if _cache is not None:
        return _cache
    try:
        with closing(open_object(_MANIFEST_KEY)) as body:
            _cache = json.loads(body.read())
    except (BotoCoreError, ClientError, ValueError) as exc:
        warnings.warn(
            f"could not fetch the live release manifest ({exc!r}); falling back "
            "to the snapshot shipped with this package version, which may be stale",
            stacklevel=3,
        )
        _cache = {"latest": _FALLBACK_LATEST, "releases": _FALLBACK_RELEASES}
    return _cache


def releases() -> list[ReleaseInfo]:
    """List every release the mirror carries, and what each one supports."""
    data = _manifest()
    return [ReleaseInfo(release=name, **caps) for name, caps in data["releases"].items()]


def latest() -> str:
    """The release the archive treats as its current default."""
    return cast(str, _manifest()["latest"])


def _validate_release(release: str) -> None:
    data = _manifest()
    if release not in data["releases"]:
        known = ", ".join(data["releases"])
        raise UnknownReleaseError(f"{release!r} is not mirrored. Known releases: {known}.")


def _resolve_release(release: str | None) -> str:
    """Resolve an optional release argument, warning when it wasn't passed.

    A release resolved this way isn't stable across processes: latest()
    reads a live manifest that changes over time, cached only per process.
    Two calls that both omit release, run days apart, can silently return
    different data with no record of which release either one actually
    used. Pass release explicitly for anything you'll want to trace back.
    """
    if release is not None:
        return release
    resolved = latest()
    warnings.warn(
        f"no release specified; resolved to {resolved!r}. Pass release= "
        "explicitly for a reproducible result.",
        UserWarning,
        stacklevel=3,
    )
    return resolved


def _require(release: str, capability: str) -> None:
    _validate_release(release)
    data = _manifest()
    if not data["releases"][release][capability]:
        raise ReleaseCapabilityError(
            f"{release!r} has no {capability.replace('_', ' ')}. Only "
            f"{data['latest']} carries the derived layer today. Call "
            "releases() to see what each release supports, or use query() "
            "against the raw parquet tables instead."
        )
