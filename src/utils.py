"""Utility functions for PyDupe."""

import os
from datetime import datetime


def format_size(size_bytes: int) -> str:
    """Convert bytes to human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def format_date(timestamp: float) -> str:
    """Convert timestamp to readable date string."""
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")


def open_in_explorer(path: str) -> None:
    """Open the containing folder in Windows Explorer and select the file."""
    if os.path.exists(path):
        os.system(f'explorer /select,"{path}"')


def get_file_info(path: str) -> dict | None:
    """Get file metadata. Returns None if file can't be accessed."""
    try:
        stat = os.stat(path)
        return {
            "path": path,
            "name": os.path.basename(path),
            "size": stat.st_size,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
        }
    except (OSError, PermissionError):
        return None
