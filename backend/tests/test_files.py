import pytest

from app.core.errors import InvalidFilenameError
from app.services.file_service import validate_filename


def test_upload_list_download_delete(logged_in):
    assert logged_in.put("/api/files/a.txt", content=b"hello").status_code == 201
    listed = logged_in.get("/api/files").json()
    assert [f["name"] for f in listed["files"]] == ["a.txt"]
    assert logged_in.get("/api/files/a.txt").content == b"hello"
    assert logged_in.delete("/api/files/a.txt").status_code == 200
    assert logged_in.get("/api/files/a.txt").status_code == 404


def test_existing_file_is_not_overwritten(logged_in):
    logged_in.put("/api/files/a.txt", content=b"first")
    assert logged_in.put("/api/files/a.txt", content=b"second").status_code == 409
    assert logged_in.get("/api/files/a.txt").content == b"first"


def test_too_large_file_is_rejected(logged_in):
    response = logged_in.put("/api/files/big.bin", content=b"x" * 1001)
    assert response.status_code == 413
    assert logged_in.get("/api/files").json()["total_count"] == 0


@pytest.mark.parametrize("name", ["..", "../x", "a/b", "a\\b", ".env", "CON.txt", ""])
def test_dangerous_names_are_rejected(name):
    with pytest.raises(InvalidFilenameError):
        validate_filename(name)
