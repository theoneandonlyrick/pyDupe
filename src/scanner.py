"""Core scanning logic with funnel strategy for finding duplicates."""

import hashlib
import os
from collections import defaultdict
from typing import Callable, Generator

# Chunk size for reading files (4KB for partial hash, 64KB for full hash)
PARTIAL_HASH_SIZE = 4096
CHUNK_SIZE = 65536


def walk_folder(path: str) -> Generator[str, None, None]:
    """
    Recursively yield all file paths in a directory.
    Skips files that can't be accessed.
    """
    try:
        for entry in os.scandir(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    yield entry.path
                elif entry.is_dir(follow_symlinks=False):
                    yield from walk_folder(entry.path)
            except (PermissionError, OSError):
                continue
    except (PermissionError, OSError):
        pass


def get_file_size(path: str) -> int | None:
    """Get file size, returns None if file can't be accessed."""
    try:
        return os.path.getsize(path)
    except (OSError, PermissionError):
        return None


def hash_file_partial(path: str) -> str | None:
    """Hash the first 4KB of a file. Returns None on error."""
    try:
        with open(path, 'rb') as f:
            data = f.read(PARTIAL_HASH_SIZE)
            return hashlib.md5(data).hexdigest()
    except (OSError, PermissionError):
        return None


def hash_file_full(path: str) -> str | None:
    """Hash entire file using SHA256. Returns None on error."""
    try:
        sha256 = hashlib.sha256()
        with open(path, 'rb') as f:
            while chunk := f.read(CHUNK_SIZE):
                sha256.update(chunk)
        return sha256.hexdigest()
    except (OSError, PermissionError):
        return None


def matches_extensions(file_path: str, extensions: set[str] | None) -> bool:
    """Check if file matches allowed extensions. None means all extensions."""
    if not extensions:
        return True
    ext = os.path.splitext(file_path)[1].lower().lstrip('.')
    return ext in extensions


def find_duplicates(
    folder_path: str,
    progress_callback: Callable[[str, int, int], None] | None = None,
    min_size: int = 0,
    extensions: set[str] | None = None,
) -> dict[str, list[str]]:
    """
    Find duplicate files using the funnel strategy.
    
    Args:
        folder_path: Root folder to scan
        progress_callback: Optional callback(stage, current, total) for progress updates
        min_size: Minimum file size in bytes (0 = no minimum)
        extensions: Set of allowed extensions (e.g. {'jpg', 'png'}), None = all files
    
    Returns:
        Dict mapping hash -> list of duplicate file paths
    """
    
    def report(stage: str, current: int, total: int):
        if progress_callback:
            progress_callback(stage, current, total)
    
    # Step 1: Group files by size
    report("Scanning files...", 0, 0)
    size_groups: dict[int, list[str]] = defaultdict(list)
    file_count = 0
    
    for file_path in walk_folder(folder_path):
        # Check extension filter
        if not matches_extensions(file_path, extensions):
            continue
            
        size = get_file_size(file_path)
        if size is not None and size > min_size:  # Apply min size filter
            size_groups[size].append(file_path)
            file_count += 1
            if file_count % 100 == 0:
                report("Scanning files...", file_count, 0)
    
    # Filter to only sizes with multiple files
    size_candidates = {s: paths for s, paths in size_groups.items() if len(paths) > 1}
    candidate_count = sum(len(paths) for paths in size_candidates.values())
    report("Size filtering complete", candidate_count, file_count)
    
    # Step 2: Partial hash for size matches
    partial_groups: dict[str, list[str]] = defaultdict(list)
    processed = 0
    
    for size, paths in size_candidates.items():
        for path in paths:
            partial_hash = hash_file_partial(path)
            if partial_hash:
                # Combine size + partial hash for uniqueness
                key = f"{size}_{partial_hash}"
                partial_groups[key].append(path)
            processed += 1
            if processed % 50 == 0:
                report("Partial hashing...", processed, candidate_count)
    
    # Filter to only partial hashes with multiple files
    partial_candidates = {h: paths for h, paths in partial_groups.items() if len(paths) > 1}
    partial_count = sum(len(paths) for paths in partial_candidates.values())
    report("Partial hash complete", partial_count, candidate_count)
    
    # Step 3: Full hash for partial hash matches
    full_groups: dict[str, list[str]] = defaultdict(list)
    processed = 0
    
    for partial_key, paths in partial_candidates.items():
        for path in paths:
            full_hash = hash_file_full(path)
            if full_hash:
                full_groups[full_hash].append(path)
            processed += 1
            if processed % 10 == 0:
                report("Full hashing...", processed, partial_count)
    
    # Final filter: only groups with actual duplicates
    duplicates = {h: paths for h, paths in full_groups.items() if len(paths) > 1}
    
    total_dupes = sum(len(paths) - 1 for paths in duplicates.values())  # -1 for original
    report("Complete", total_dupes, file_count)
    
    return duplicates


if __name__ == "__main__":
    # Quick test
    import sys
    
    def print_progress(stage: str, current: int, total: int):
        print(f"{stage}: {current}/{total}")
    
    if len(sys.argv) > 1:
        test_path = sys.argv[1]
    else:
        test_path = "."
    
    print(f"Scanning: {test_path}")
    dupes = find_duplicates(test_path, print_progress)
    
    print(f"\nFound {len(dupes)} duplicate groups:")
    for hash_val, paths in dupes.items():
        print(f"\n[{hash_val[:8]}...] ({len(paths)} files)")
        for p in paths:
            print(f"  - {p}")
