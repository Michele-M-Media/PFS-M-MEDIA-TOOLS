"""Data models used by the desktop application and its job runner."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from .i18n import DEFAULT_LANGUAGE, normalize_language


class JobStatus(str, Enum):
    """Stable, language-neutral job status identifiers."""

    QUEUED = "queued"
    PREFLIGHT = "preflight"
    RUNNING = "running"
    FINALIZING = "finalizing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @classmethod
    def from_value(cls, value: str | "JobStatus") -> "JobStatus":
        if isinstance(value, cls):
            return value
        legacy = {
            "In coda": cls.QUEUED,
            "Controllo": cls.PREFLIGHT,
            "In esecuzione": cls.RUNNING,
            "Completato": cls.SUCCEEDED,
            "Errore": cls.FAILED,
            "Annullato": cls.CANCELLED,
            "Queued": cls.QUEUED,
            "Preflight": cls.PREFLIGHT,
            "Running": cls.RUNNING,
            "Finalizing": cls.FINALIZING,
            "Finalizzazione": cls.FINALIZING,
            "Completed": cls.SUCCEEDED,
            "Failed": cls.FAILED,
            "Cancelled": cls.CANCELLED,
        }
        text = str(value)
        if text in legacy:
            return legacy[text]
        return cls(text)


@dataclass
class Job:
    """A serializable MkPFS operation."""

    title: str
    argv: list[str]
    source: str = ""
    output: str = ""
    language: str = DEFAULT_LANGUAGE
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: JobStatus = JobStatus.QUEUED
    progress: int | None = None
    return_code: int | None = None
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    error: str = ""
    warning: str = ""
    operation: str = ""
    preset: str = ""
    notify_on_complete: bool = True
    generate_sha256: bool = False
    cleanup_partial_output: bool = False
    output_existed_before: bool = False
    sha256: str = ""
    sha256_file: str = ""
    source_size: int | None = None
    output_size: int | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["language"] = normalize_language(self.language)
        argv = list(self.argv)
        for index, value in enumerate(argv[:-1]):
            if value == "--ekpfs-key":
                argv[index + 1] = "<redacted>"
        data["argv"] = argv
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Job":
        payload = dict(data)
        payload["status"] = JobStatus.from_value(payload.get("status", JobStatus.QUEUED.value))
        payload["language"] = normalize_language(payload.get("language", DEFAULT_LANGUAGE))
        return cls(**payload)
