"""Tests marked needs_aws read the real Requester Pays buckets, so they are
skipped on a machine with no AWS credentials (CI has none)."""

import pytest
from botocore.session import Session


def pytest_collection_modifyitems(items):
    if Session().get_credentials() is not None:
        return
    skip = pytest.mark.skip(reason="no AWS credentials for the Requester Pays mirror")
    for item in items:
        if "needs_aws" in item.keywords:
            item.add_marker(skip)
