"""File metadata response schemas.

Uploads use the raw request body and downloads return the file itself,
so neither needs a request model.
"""

from pydantic import AwareDatetime, BaseModel, Field


class FileInfo(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    size_bytes: int = Field(ge=0)
    modified_at: AwareDatetime


class FileDownloadInfo(FileInfo):
    media_type: str = "application/octet-stream"


class FileListResponse(BaseModel):
    files: list[FileInfo]
    total_count: int = Field(ge=0)
    total_size_bytes: int = Field(ge=0)
    max_upload_size_bytes: int = Field(gt=0)


class FileUploadResponse(BaseModel):
    file: FileInfo


class FileDeleteResponse(BaseModel):
    name: str
    deleted: bool = True
