def validate_api_path(path: str) -> str:
    """Only allow relative API paths so a proxy cannot escape its base URL."""
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("path must be a relative API path starting with a single '/'")
    if "://" in path or "\n" in path or "\r" in path:
        raise ValueError("path must not contain a scheme, host, or newlines")
    return path
