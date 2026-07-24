from mkpfs_studio.models import Job
from mkpfs_studio.runner import JobRunner


def test_progress_lines_are_coalesced_and_do_not_flood_log() -> None:
    updates = []
    logs = []
    runner = JobRunner(on_update=lambda job: updates.append(job.progress), on_log=lambda job, line: logs.append(line))
    try:
        job = Job(title="test", argv=[])
        runner._emit(job, "[--------------------------------]   0% compress @ 40.0 MB/s ETA 1s\n")
        runner._emit(job, "[--------------------------------]   0% compress @ 41.0 MB/s ETA 1s\n")
        runner._emit(job, "[###-----------------------------]  10% compress @ 42.0 MB/s ETA 1s\n")
        runner._emit(job, "[###-----------------------------]  10% compress @ 43.0 MB/s ETA 1s\n")
        runner._emit(job, "[################################] 100% compress @ 44.0 MB/s\n")

        assert updates == [0, 10, 100]
        assert len(logs) == 3
        assert "0% compress" in logs[0]
        assert "10% compress" in logs[1]
        assert "100% compress" in logs[2]
    finally:
        runner.shutdown()


def test_sha256_helper_matches_known_digest(tmp_path) -> None:
    import threading

    from mkpfs_studio.runner import _sha256_file

    path = tmp_path / "sample.bin"
    path.write_bytes(b"abc")
    assert _sha256_file(path, threading.Event()) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_queue_pause_and_resume_state() -> None:
    runner = JobRunner(on_update=lambda job: None, on_log=lambda job, line: None)
    try:
        assert runner.queue_paused is False
        runner.pause_queue()
        assert runner.queue_paused is True
        runner.resume_queue()
        assert runner.queue_paused is False
    finally:
        runner.shutdown()


def test_partial_output_cleanup_only_removes_failed_new_file(tmp_path) -> None:
    from mkpfs_studio.models import JobStatus
    from mkpfs_studio.runner import _remove_new_partial_output

    partial = tmp_path / "partial.ffpfsc"
    partial.write_bytes(b"partial")
    job = Job(
        title="failed",
        argv=[],
        output=str(partial),
        status=JobStatus.FAILED,
        return_code=1,
        cleanup_partial_output=True,
        output_existed_before=False,
    )
    assert _remove_new_partial_output(job) == partial
    assert not partial.exists()

    completed = tmp_path / "completed.ffpfsc"
    completed.write_bytes(b"complete")
    hash_cancel = Job(
        title="cancelled hash",
        argv=[],
        output=str(completed),
        status=JobStatus.CANCELLED,
        return_code=0,
        cleanup_partial_output=True,
        output_existed_before=False,
    )
    assert _remove_new_partial_output(hash_cancel) is None
    assert completed.exists()
