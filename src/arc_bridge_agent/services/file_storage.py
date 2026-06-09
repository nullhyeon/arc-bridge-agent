from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Final


ALLOWED_UPLOAD_EXTENSIONS: Final = {".pdf", ".png", ".jpg", ".jpeg"}
MAX_ORIGINAL_FILENAME_LENGTH: Final = 120
MAX_UPLOAD_BYTES: Final = 10 * 1024 * 1024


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
    original_filename: str | None


class LocalFileStorage:
    def __init__(self, root: str | Path = Path("storage") / "uploads"):
        self.root = Path(root).resolve()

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
            original_filename=_safe_original_filename(filename),
        )

    def validate_upload(self, *, filename: str, content: bytes) -> str:
        extension = Path(filename or "").suffix.lower()
        if extension not in ALLOWED_UPLOAD_EXTENSIONS:
            raise UnsupportedFileExtensionError(f"Unsupported file extension: {extension or '<none>'}")
        if len(content) > MAX_UPLOAD_BYTES:
            raise FileTooLargeError(f"Uploaded file exceeds {MAX_UPLOAD_BYTES} bytes")
        return extension

    def download_path(self, path: str | Path) -> Path:
        file_path = Path(path).resolve()
        try:
            file_path.relative_to(self.root)
        except ValueError as exc:
            raise FileNotFoundError(path) from exc
        if not file_path.is_file():
            raise FileNotFoundError(path)
        return file_path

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


def _safe_original_filename(filename: str) -> str | None:
    candidate = (filename or "").replace("\\", "/").split("/")[-1]
    cleaned = "".join(char for char in candidate if _is_allowed_filename_char(char)).strip()
    if not _has_visible_stem(cleaned):
        return None
    return _truncate_filename(cleaned)


def _is_allowed_filename_char(char: str) -> bool:
    return 32 <= ord(char) < 127 or (ord(char) >= 128 and char.isprintable())


def _has_visible_stem(filename: str) -> bool:
    if not filename:
        return False
    if filename.startswith(".") and not Path(filename).suffix:
        return False
    return bool(Path(filename).stem.strip(" ."))


def _truncate_filename(filename: str) -> str:
    if len(filename) <= MAX_ORIGINAL_FILENAME_LENGTH:
        return filename
    suffix = Path(filename).suffix
    stem = Path(filename).stem
    max_stem_length = MAX_ORIGINAL_FILENAME_LENGTH - len(suffix)
    if max_stem_length <= 0:
        return filename[:MAX_ORIGINAL_FILENAME_LENGTH]
    return f"{stem[:max_stem_length]}{suffix}"
