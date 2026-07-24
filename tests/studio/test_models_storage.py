from mkpfs_studio.models import Job, JobStatus


def test_job_roundtrip() -> None:
    job = Job(title="Test", argv=["inspect", "x.ffpfs"], status=JobStatus.SUCCEEDED, return_code=0)
    restored = Job.from_dict(job.to_dict())
    assert restored.id == job.id
    assert restored.status is JobStatus.SUCCEEDED
    assert restored.argv == job.argv


def test_job_history_redacts_ekpfs_key() -> None:
    secret = "a" * 64
    job = Job(title="Encrypted", argv=["verify", "x.ffpfs", "--ekpfs-key", secret])
    stored = job.to_dict()
    assert secret not in stored["argv"]
    assert stored["argv"][-1] == "<redacted>"


def test_legacy_italian_status_is_migrated() -> None:
    restored = Job.from_dict({"title": "Old", "argv": [], "status": "Completato"})
    assert restored.status is JobStatus.SUCCEEDED


def test_job_language_defaults_to_english() -> None:
    job = Job(title="Test", argv=[])
    assert job.language == "en"


def test_smart_workflow_fields_roundtrip() -> None:
    job = Job(
        title="Create",
        argv=["pack", "file", "a", "b"],
        operation="create",
        preset="balanced",
        generate_sha256=True,
        cleanup_partial_output=True,
        sha256="abc",
        output_size=123,
    )
    restored = Job.from_dict(job.to_dict())
    assert restored.operation == "create"
    assert restored.preset == "balanced"
    assert restored.generate_sha256 is True
    assert restored.cleanup_partial_output is True
    assert restored.output_size == 123
