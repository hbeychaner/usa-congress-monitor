"""A real index survives export, restore and comparison, vectors included."""

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk

from cdm.backup.exporters import IndexExporter
from cdm.backup.models import BackupFolder, BackupOrigin, BackupSuffix
from cdm.backup.payload import SecretGuard
from cdm.backup.restore import BackupReader, IndexRestorer
from cdm.backup.retention import RetentionPolicy
from cdm.backup.service import BackupService, RevisionReader
from cdm.config.app_config import BackupConfig
from tests.unit.test_backup import FolderDestination

RECORDS = 450


@pytest.fixture
def client() -> Iterator[Elasticsearch]:
    url = os.environ.get("BACKUP_TEST_URL")
    if not url:
        pytest.skip("Set BACKUP_TEST_URL to an isolated Elasticsearch server")
    client = Elasticsearch(url, request_timeout=30)
    yield client
    client.close()


def test_export_restore_and_sample_check(client: Elasticsearch, tmp_path: Path) -> None:
    prefix = f"backup-test-{uuid4().hex}"
    vectors, empty, restored = f"{prefix}-vectors", f"{prefix}-empty", f"restored-{prefix}"
    config = BackupConfig(
        backup_remote="store:", backup_staging_dir=tmp_path / "staging",
        backup_index_pattern=f"{prefix}-*", backup_min_free_bytes=1,
        backup_page_docs=100, backup_sample_docs=50,
    )
    try:
        client.indices.create(
            index=vectors, aliases={f"{prefix}-read": {}},
            mappings={
                "dynamic": "false",
                "properties": {"embedding": {"type": "dense_vector", "dims": 3}},
            },
        )
        client.indices.create(index=empty)
        bulk(
            client,
            (
                {
                    "_index": vectors, "_id": str(number),
                    "_source": {"title": f"Ünïcode {number}", "embedding": [number, 0.25, 1.5]},
                }
                for number in range(RECORDS)
            ),
            refresh="wait_for",
        )
        before = set(client.indices.get(index="*", expand_wildcards="open"))
        restorer = IndexRestorer(client)
        destination = FolderDestination(tmp_path / "store")
        service = BackupService(
            config, destination, (IndexExporter(client, config),), restorer,
            RetentionPolicy(config), SecretGuard([]), RevisionReader(tmp_path),
            lambda: client.info()["version"]["number"],
        )
        folder = service.create(BackupOrigin.MANUAL).folder
        assert set(client.indices.get(index="*", expand_wildcards="open")) == before

        reader = BackupReader(destination, folder)
        verification = reader.verification()
        assert verification is not None
        assert {item.index: item.records for item in verification.restored} == {
            vectors: 50, empty: 0,
        }
        restorer.create(restored, reader.metadata(vectors))
        path = f"{BackupFolder.INDICES}/{vectors}{BackupSuffix.DOCUMENTS}"
        assert restorer.load(restored, reader.documents(path)) == RECORDS
        found = client.search(
            index=restored, size=1, query={"ids": {"values": ["7"]}},
            source={"exclude_vectors": False},
        )["hits"]["hits"][0]["_source"]
        assert found == {"title": "Ünïcode 7", "embedding": [7, 0.25, 1.5]}
        assert client.indices.get(index=restored)[restored]["aliases"] == {}
        client.indices.delete(index=vectors)
        restorer.create(vectors, reader.metadata(vectors), aliases=True)
        assert client.indices.exists_alias(name=f"{prefix}-read", index=vectors)
    finally:
        for index in (vectors, empty, restored):
            client.indices.delete(index=index, ignore_unavailable=True)
