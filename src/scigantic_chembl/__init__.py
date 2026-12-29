"""Query ChEMBL directly from an S3 mirror. No download, no local database."""

from importlib.metadata import PackageNotFoundError, version as _version

from .activities import activities
from .auth import MissingCredentialsError
from .cache import cache_dir, disable_cache, enable_cache, is_cache_enabled
from .cache import resolve as cache_resolve
from .connection import connect, query
from .releases import (
    ReleaseCapabilityError,
    ReleaseInfo,
    UnknownReleaseError,
    latest,
    releases,
)
from .patents import patents, surechembl_ids
from .similarity import similar_compounds
from .substructure import substructure_search

try:
    __version__ = _version("scigantic-chembl")
except PackageNotFoundError:
    # Running from a source checkout with no install (editable or not).
    __version__ = "0.0.0"

__all__ = [
    "activities",
    "connect",
    "query",
    "similar_compounds",
    "substructure_search",
    "patents",
    "surechembl_ids",
    "releases",
    "latest",
    "enable_cache",
    "disable_cache",
    "is_cache_enabled",
    "cache_dir",
    "cache_resolve",
    "MissingCredentialsError",
    "ReleaseInfo",
    "ReleaseCapabilityError",
    "UnknownReleaseError",
]
