import pytest

from taxi_pipeline.monthly import (
    find_duplicate_content_sources,
    require_duplicate_content_consent,
)
from taxi_pipeline.validation import InputError


def test_finds_other_completed_source_with_same_hash():
    files = {
        "data/sample/batch_a.parquet": {"status": "complete", "sha256": "abc"},
        "data/sample/batch_b.parquet": {"status": "complete", "sha256": "abc"},
    }

    assert find_duplicate_content_sources(
        files, "data/sample/batch_b.parquet", "abc"
    ) == ["data/sample/batch_a.parquet"]


def test_ignores_same_path_incomplete_and_different_hash():
    files = {
        "data/sample/current.parquet": {"status": "started", "sha256": "abc"},
        "data/sample/other_started.parquet": {"status": "started", "sha256": "abc"},
        "data/sample/other_complete.parquet": {"status": "complete", "sha256": "different"},
    }

    assert find_duplicate_content_sources(
        files, "data/sample/current.parquet", "abc"
    ) == []


def test_returns_all_matching_completed_paths_sorted():
    files = {
        "z-copy.parquet": {"status": "complete", "sha256": "abc"},
        "a-copy.parquet": {"status": "complete", "sha256": "abc"},
    }

    assert find_duplicate_content_sources(files, "new-copy.parquet", "abc") == [
        "a-copy.parquet",
        "z-copy.parquet",
    ]


def test_duplicate_content_requires_explicit_consent():
    with pytest.raises(InputError, match="--allow-identical-content"):
        require_duplicate_content_consent(["data/sample/batch_a.parquet"], False)


def test_explicit_consent_allows_identical_content():
    require_duplicate_content_consent(["data/sample/batch_a.parquet"], True)
    require_duplicate_content_consent([], False)
