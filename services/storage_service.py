import os
import re
import shutil
import uuid
from pathlib import Path
from fastapi import UploadFile
from core.config import settings

class StorageService:
    ALLOWED_EXTENSIONS = {
        ".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xls", ".xlsx", ".txt", ".csv"
    }
    MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

    @staticmethod
    def validate_upload(file: UploadFile) -> None:
        file_name = file.filename or ""
        ext = Path(file_name).suffix.lower()
        if ext not in StorageService.ALLOWED_EXTENSIONS:
            raise ValueError("Unsupported file type")

        current_pos = file.file.tell()
        file.file.seek(0, os.SEEK_END)
        size = file.file.tell()
        file.file.seek(current_pos)
        if size > StorageService.MAX_FILE_SIZE_BYTES:
            raise ValueError("File exceeds maximum allowed size of 10MB")

    @staticmethod
    def _safe_filename(original_name: str) -> str:
        base_name = Path(original_name or "").name
        cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base_name).strip("._")
        if not cleaned:
            cleaned = "upload.bin"
        return f"{uuid.uuid4().hex}_{cleaned}"

    @staticmethod
    def save_file(file: UploadFile, subfolder: str) -> str:
        """
        Save a file locally or to S3 (currently only local is implemented).
        Returns the relative file path.
        """
        if settings.STORAGE_TYPE == "local":
            StorageService.validate_upload(file)
            upload_dir = os.path.join(settings.UPLOAD_DIR, subfolder)
            os.makedirs(upload_dir, exist_ok=True)

            safe_name = StorageService._safe_filename(file.filename or "upload.bin")
            file_path = os.path.abspath(os.path.join(upload_dir, safe_name))
            upload_dir_abs = os.path.abspath(upload_dir)
            if not file_path.startswith(upload_dir_abs + os.sep):
                raise ValueError("Invalid upload file path")

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # Return relative path for database
            return f"{subfolder}/{safe_name}"
        else:
            # Placeholder for S3 implementation
            raise NotImplementedError("S3 storage not yet implemented")

    @staticmethod
    def get_file_url(file_path: str) -> str:
        if settings.STORAGE_TYPE == "local":
            return f"/static/uploads/{file_path}"
        return file_path

    @staticmethod
    def get_absolute_path(file_path: str) -> str:
        return os.path.abspath(os.path.join(settings.UPLOAD_DIR, file_path))
