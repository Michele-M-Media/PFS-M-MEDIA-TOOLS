"""Sequential, cancellable subprocess runner for MkPFS jobs."""

from __future__ import annotations

import hashlib
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable

from .i18n import translate
from .models import Job, JobStatus

ProgressCallback = Callable[[Job], None]
LogCallback = Callable[[Job, str], None]
_PERCENT = re.compile(r"(?<!\d)(100|[1-9]?\d)%")
_PROGRESS_LINE = re.compile(r"^\[[#\-]+\]\s+(100|[1-9]?\d)%\s+([A-Za-z_]+)")


def _self_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--cli"]
    return [sys.executable, "-m", "mkpfs_studio", "--cli"]


def _folder_size(path: Path) -> tuple[int, int]:
    total = 0
    count = 0
    for item in path.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
                count += 1
        except OSError:
            continue
    return total, count


def _redacted_command(command: list[str]) -> str:
    safe = list(command)
    for index, value in enumerate(safe[:-1]):
        if value == "--ekpfs-key":
            safe[index + 1] = "<redacted>"
    return subprocess.list2cmdline(safe)


def _human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def _sha256_file(path: Path, cancelled: threading.Event) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(4 * 1024 * 1024):
            if cancelled.is_set():
                raise InterruptedError
            digest.update(chunk)
    return digest.hexdigest()


def _remove_new_partial_output(job: Job) -> Path | None:
    if not (
        job.cleanup_partial_output
        and not job.output_existed_before
        and job.status in {JobStatus.FAILED, JobStatus.CANCELLED}
        and job.return_code != 0
        and job.output
    ):
        return None
    partial = Path(job.output).expanduser()
    if not partial.is_file():
        return None
    partial.unlink()
    return partial


class JobRunner:
    """Runs jobs one at a time and emits thread-safe callbacks."""

    def __init__(self, on_update: ProgressCallback, on_log: LogCallback) -> None:
        self._on_update = on_update
        self._on_log = on_log
        self._queue: queue.Queue[Job | None] = queue.Queue()
        self._thread = threading.Thread(target=self._worker, name="pfs-studio-runner", daemon=True)
        self._process: subprocess.Popen[str] | None = None
        self._current: Job | None = None
        self._cancel = threading.Event()
        self._shutdown = threading.Event()
        self._queue_paused = threading.Event()
        self._last_progress_event: dict[str, tuple[str, int]] = {}
        self._thread.start()

    @property
    def current(self) -> Job | None:
        return self._current

    @property
    def queue_paused(self) -> bool:
        return self._queue_paused.is_set()

    def pause_queue(self) -> None:
        self._queue_paused.set()

    def resume_queue(self) -> None:
        self._queue_paused.clear()

    def submit(self, job: Job) -> None:
        self._queue.put(job)
        self._on_update(job)

    def cancel_current(self) -> bool:
        if self._current is None:
            return False
        self._cancel.set()
        process = self._process
        if process and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
        return True

    def shutdown(self) -> None:
        self._shutdown.set()
        self.cancel_current()
        self._queue.put(None)

    def _emit(self, job: Job, text: str) -> None:
        line = text.rstrip("\r\n")
        progress_match = _PROGRESS_LINE.match(line)
        if progress_match:
            percent = int(progress_match.group(1))
            stage = progress_match.group(2).lower()
            previous = self._last_progress_event.get(job.id)

            # The CLI can emit hundreds of identical lines per percentage point.
            # Update the GUI only when the visible percentage or stage changes.
            if previous != (stage, percent):
                job.progress = percent
                self._on_update(job)
                self._last_progress_event[job.id] = (stage, percent)

                # Keep useful milestones in the saved log without flooding the
                # Tk event queue and delaying the final Completed/Failed state.
                if previous is None or previous[0] != stage or percent == 100 or percent % 10 == 0:
                    self._on_log(job, line)
            return

        self._on_log(job, line)
        match = _PERCENT.search(line)
        if match:
            percent = int(match.group(1))
            if job.progress != percent:
                job.progress = percent
                self._on_update(job)

    def _preflight(self, job: Job) -> None:
        job.status = JobStatus.PREFLIGHT
        self._on_update(job)
        source = Path(job.source).expanduser() if job.source else None
        output = Path(job.output).expanduser() if job.output else None
        source_size = 0
        if source:
            if not source.exists():
                raise FileNotFoundError(translate("runner.source_missing", job.language, source=source))
            if source.is_dir():
                source_size, count = _folder_size(source)
                self._emit(job, translate("runner.preflight_folder", job.language, count=count, size=_human_size(source_size)))
            else:
                source_size = source.stat().st_size
                self._emit(job, translate("runner.preflight_file", job.language, size=_human_size(source_size)))
            job.source_size = source_size
        if output:
            job.output_existed_before = output.exists()
            parent = output if output.is_dir() else output.parent
            parent.mkdir(parents=True, exist_ok=True)
            try:
                with tempfile.NamedTemporaryFile(prefix=".pfs-write-test-", dir=parent, delete=True):
                    pass
            except OSError as exc:
                raise PermissionError(translate("runner.output_not_writable", job.language, path=parent)) from exc
            try:
                free = shutil.disk_usage(parent).free
            except OSError:
                self._emit(job, translate("runner.free_space_unavailable", job.language))
            else:
                self._emit(job, translate("runner.free_space", job.language, size=_human_size(free)))
                required = max(64 * 1024 * 1024, int(source_size * 1.05)) if source_size else 0
                if required and free < required:
                    raise OSError(translate("runner.insufficient_space", job.language, required=_human_size(required), free=_human_size(free)))

    def _worker(self) -> None:
        while not self._shutdown.is_set():
            job = self._queue.get()
            if job is None:
                return
            while self._queue_paused.is_set() and not self._shutdown.is_set():
                time.sleep(0.1)
            if self._shutdown.is_set():
                return
            self._current = job
            self._cancel.clear()
            self._last_progress_event.pop(job.id, None)
            try:
                self._preflight(job)
                if self._cancel.is_set():
                    raise InterruptedError
                job.status = JobStatus.RUNNING
                job.started_at = time.time()
                self._on_update(job)
                command = [*_self_command(), *job.argv]
                self._emit(job, "$ " + _redacted_command(command))
                env = os.environ.copy()
                env["PYTHONUNBUFFERED"] = "1"
                env["PYTHONUTF8"] = "1"
                env["PYTHONIOENCODING"] = "utf-8:replace"
                env["MKPFS_NO_UTF8"] = "1"
                env["MKPFS_NO_COLOR"] = "1"
                creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                self._process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    env=env,
                    creationflags=creationflags,
                )
                assert self._process.stdout is not None
                for line in iter(self._process.stdout.readline, ""):
                    if line:
                        self._emit(job, line)
                    if self._cancel.is_set():
                        break
                if self._cancel.is_set() and self._process.poll() is None:
                    self._process.terminate()
                return_code = self._process.wait()
                job.return_code = return_code
                if self._cancel.is_set():
                    job.status = JobStatus.CANCELLED
                elif return_code == 0:
                    output_path = Path(job.output).expanduser() if job.output else None
                    if output_path and output_path.is_file():
                        try:
                            job.output_size = output_path.stat().st_size
                        except OSError:
                            job.output_size = None
                    if job.generate_sha256 and output_path and output_path.is_file():
                        job.status = JobStatus.FINALIZING
                        job.progress = 100
                        self._on_update(job)
                        self._emit(job, translate("runner.sha256_start", job.language))
                        try:
                            job.sha256 = _sha256_file(output_path, self._cancel)
                            sidecar = output_path.with_name(output_path.name + ".sha256")
                            sidecar.write_text(f"{job.sha256}  {output_path.name}\n", encoding="ascii")
                            job.sha256_file = str(sidecar)
                            self._emit(job, translate("runner.sha256_done", job.language, file=sidecar))
                        except InterruptedError:
                            raise
                        except OSError as exc:
                            job.warning = translate("runner.sha256_failed", job.language, error=exc)
                            self._emit(job, job.warning)
                    job.status = JobStatus.SUCCEEDED
                    job.progress = 100
                else:
                    job.status = JobStatus.FAILED
                    job.error = translate("runner.exit_code", job.language, code=return_code)
            except InterruptedError:
                job.status = JobStatus.CANCELLED
            except Exception as exc:  # noqa: BLE001 - boundary around external process
                job.status = JobStatus.FAILED
                job.error = str(exc)
                self._emit(job, translate("runner.error", job.language, error=exc))
            finally:
                try:
                    partial = _remove_new_partial_output(job)
                    if partial is not None:
                        self._emit(job, translate("runner.partial_removed", job.language, file=partial))
                except OSError as exc:
                    self._emit(job, translate("runner.partial_remove_failed", job.language, error=exc))
                job.finished_at = time.time()
                self._process = None
                self._last_progress_event.pop(job.id, None)
                self._on_update(job)
                self._current = None
