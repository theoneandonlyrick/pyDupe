"""SQLite database operations for storing scan results."""

import os
import sqlite3
from dataclasses import dataclass
from typing import Generator


@dataclass
class FileRecord:
    """Represents a file in the database."""
    id: int
    path: str
    name: str
    size: int
    full_hash: str
    created: float
    group_id: int


DB_PATH = os.path.join(os.path.dirname(__file__), "..", "pydupe.db")


def get_connection() -> sqlite3.Connection:
    """Get a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            size INTEGER NOT NULL,
            full_hash TEXT,
            created REAL,
            group_id INTEGER
        );
        
        CREATE INDEX IF NOT EXISTS idx_files_hash ON files(full_hash);
        CREATE INDEX IF NOT EXISTS idx_files_group ON files(group_id);
        CREATE INDEX IF NOT EXISTS idx_files_size ON files(size);
    """)
    
    conn.commit()
    conn.close()


def clear_db() -> None:
    """Clear all data from the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM files")
    conn.commit()
    conn.close()


def insert_duplicate_group(hash_value: str, file_paths: list[str], file_info: dict[str, dict]) -> int:
    """
    Insert a group of duplicate files.
    
    Args:
        hash_value: The full hash shared by all files
        file_paths: List of file paths in this duplicate group
        file_info: Dict mapping path -> {size, created} metadata
    
    Returns:
        The group_id assigned to this group
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get next group_id
    cursor.execute("SELECT COALESCE(MAX(group_id), 0) + 1 FROM files")
    group_id = cursor.fetchone()[0]
    
    for path in file_paths:
        info = file_info.get(path, {})
        cursor.execute("""
            INSERT OR REPLACE INTO files (path, name, size, full_hash, created, group_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            path,
            os.path.basename(path),
            info.get("size", 0),
            hash_value,
            info.get("created", 0),
            group_id
        ))
    
    conn.commit()
    conn.close()
    return group_id


def save_duplicates(duplicates: dict[str, list[str]]) -> None:
    """
    Save all duplicate groups to database.
    
    Args:
        duplicates: Dict mapping hash -> list of file paths
    """
    init_db()
    clear_db()
    
    for hash_value, paths in duplicates.items():
        # Gather file info
        file_info = {}
        for path in paths:
            try:
                stat = os.stat(path)
                file_info[path] = {
                    "size": stat.st_size,
                    "created": stat.st_ctime
                }
            except (OSError, PermissionError):
                file_info[path] = {"size": 0, "created": 0}
        
        insert_duplicate_group(hash_value, paths, file_info)


def get_duplicate_groups() -> list[tuple[int, str, list[FileRecord]]]:
    """
    Get all duplicate groups from database.
    
    Returns:
        List of (group_id, hash, [FileRecord, ...]) tuples
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT DISTINCT group_id, full_hash 
        FROM files 
        WHERE group_id IS NOT NULL
        ORDER BY group_id
    """)
    groups = cursor.fetchall()
    
    result = []
    for row in groups:
        group_id, hash_value = row["group_id"], row["full_hash"]
        
        cursor.execute("""
            SELECT id, path, name, size, full_hash, created, group_id
            FROM files
            WHERE group_id = ?
            ORDER BY created ASC
        """, (group_id,))
        
        files = [
            FileRecord(
                id=r["id"],
                path=r["path"],
                name=r["name"],
                size=r["size"],
                full_hash=r["full_hash"],
                created=r["created"],
                group_id=r["group_id"]
            )
            for r in cursor.fetchall()
        ]
        
        result.append((group_id, hash_value, files))
    
    conn.close()
    return result


def delete_file_record(file_id: int) -> None:
    """Remove a file record from the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM files WHERE id = ?", (file_id,))
    conn.commit()
    conn.close()


def get_stats() -> dict:
    """Get scan statistics."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM files")
    total_files = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT group_id) FROM files WHERE group_id IS NOT NULL")
    total_groups = cursor.fetchone()[0]
    
    cursor.execute("""
        SELECT COALESCE(SUM(size), 0) FROM files f1
        WHERE EXISTS (
            SELECT 1 FROM files f2 
            WHERE f2.group_id = f1.group_id 
            AND f2.id != f1.id
        )
        AND f1.id NOT IN (
            SELECT MIN(id) FROM files GROUP BY group_id
        )
    """)
    recoverable_bytes = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_files": total_files,
        "total_groups": total_groups,
        "recoverable_bytes": recoverable_bytes
    }
