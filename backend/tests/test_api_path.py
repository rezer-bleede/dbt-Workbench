import pytest

from app.utils.api_path import validate_api_path


def test_accepts_relative_api_paths() -> None:
    assert validate_api_path("/models") == "/models"
    assert validate_api_path("/execution/runs/123/logs") == "/execution/runs/123/logs"


@pytest.mark.parametrize(
    "path",
    [
        "models",
        "//evil.example.com/models",
        "https://evil.example.com/models",
        "/models\nHost: evil.example.com",
        "/models\r\nX: y",
    ],
)
def test_rejects_paths_that_escape_the_api_base(path: str) -> None:
    with pytest.raises(ValueError):
        validate_api_path(path)
