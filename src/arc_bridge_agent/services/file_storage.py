from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path


ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class UnsupportedFileExtensionError(ValueError):
    pass


class FileTooLargeError(ValueError):
    pass


@dataclass(frozen=True)
class StoredFile:
    path: Path
    file_hash: str
    size_bytes: int
    extension: str


class LocalFileStorage:
    def __init__(self, root: str | Path = Path("storage") / "uploads"):
        self.root = Path(root)

    def save_upload(
        self,
        *,
        case_id: str,
        document_id: str,
        filename: str,
        content: bytes,
    ) -> StoredFile:
        extension = self.validate_upload(filename=filename, content=content)
        file_hash = sha256(content).hexdigest()
        target_dir = self.root / case_id / document_id
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f"original{extension}"
        target_path.write_bytes(content)

        return StoredFile(
            path=target_path.resolve(),
            file_hash=file_hash,
            size_bytes=len(content),
            extension=extension,
        )

    def validate_upload(self, *, filename: str, content: bytes) -> str:
        extension = Path(filename or "").suffix.lower()
        if extension not in ALLOWED_UPLOAD_EXTENSIONS:
            raise UnsupportedFileExtensionError(f"Unsupported file extension: {extension or '<none>'}")
        if len(content) > MAX_UPLOAD_BYTES:
            raise FileTooLargeError(f"Uploaded file exceeds {MAX_UPLOAD_BYTES} bytes")
        return extension

    def cleanup_upload(self, path: str | Path) -> None:
        file_path = Path(path)
        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            return

        for directory in (file_path.parent, file_path.parent.parent):
            try:
                directory.rmdir()
            except OSError:
                break
