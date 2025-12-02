# PyDupe Development Plan

> **Total Estimated Time:** 7-10 Days  
> **Tech Stack:** Python 3.11+, Flet (GUI), SQLite, send2trash

---

## Phase 1: Project Setup & Core Scanner

**Duration:** 2 Days

### Day 1: Project Structure & File Walker

- [ ] Initialize project structure:
  ```
  pyDupe/
  ├── src/
  │   ├── __init__.py
  │   ├── main.py          # Entry point
  │   ├── scanner.py       # Core scanning logic
  │   ├── database.py      # SQLite operations
  │   └── utils.py         # Helper functions
  ├── tests/
  │   └── test_scanner.py
  ├── assets/
  │   └── icon.ico
  ├── requirements.txt
  └── README.md
  ```
- [ ] Create `requirements.txt`:
  ```
  flet>=0.21.0
  send2trash>=1.8.0
  ```
- [ ] Implement `walk_folder(path)` generator in `scanner.py`
- [ ] Add file metadata extraction (size, creation date, path)

### Day 2: Funnel Strategy Implementation

- [ ] **Step 1 - Size Grouping:**
  - Group files by size using dict: `{size: [file_paths]}`
  - Filter out unique sizes (only 1 file = not a duplicate)
  
- [ ] **Step 2 - Partial Hash:**
  - Read first 4KB of each file in size groups
  - Hash with MD5 (fast enough for partial)
  - Filter out unique partial hashes
  
- [ ] **Step 3 - Full Hash:**
  - Full file hash (SHA256) for remaining candidates
  - Final grouping: `{full_hash: [file_paths]}`

- [ ] Write unit tests for scanner logic

---

## Phase 2: Database Layer

**Duration:** 1 Day

### Day 3: SQLite Integration

- [ ] Design schema:
  ```sql
  CREATE TABLE files (
      id INTEGER PRIMARY KEY,
      path TEXT UNIQUE,
      size INTEGER,
      partial_hash TEXT,
      full_hash TEXT,
      created_at TIMESTAMP,
      scan_id TEXT
  );
  
  CREATE TABLE duplicate_groups (
      id INTEGER PRIMARY KEY,
      group_hash TEXT,
      scan_id TEXT
  );
  
  CREATE INDEX idx_size ON files(size);
  CREATE INDEX idx_hash ON files(full_hash);
  ```

- [ ] Implement `database.py`:
  - `init_db()` - Create tables
  - `insert_files(files)` - Batch insert
  - `get_size_groups()` - Query files grouped by size
  - `get_duplicates()` - Return final duplicate groups
  - `clear_scan(scan_id)` - Clean up after scan

---

## Phase 3: GUI Development

**Duration:** 3-4 Days

### Day 4: Basic Layout

- [ ] Create `main.py` with Flet app structure
- [ ] Build header row:
  - Path text field (read-only)
  - "Browse" button → native folder picker
- [ ] Add "SCAN" button (prominent, centered)
- [ ] Add progress indicator (hidden by default)

### Day 5: Results Table

- [ ] Create DataTable component:
  - Columns: Checkbox, Filename, Path, Size, Created Date
  - Row grouping by duplicate hash (visual separator)
- [ ] Implement row selection logic
- [ ] Add "Expand/Collapse Group" functionality

### Day 6: Actions & Context Menu

- [ ] "Mark All Except One" button:
  - Auto-select all but oldest file per group
- [ ] "Delete Selected" button:
  - Confirmation dialog
  - `send2trash()` integration
- [ ] Right-click context menu:
  - "Show in Explorer" → `os.startfile(folder)`
  - "Uncheck" / "Check"
- [ ] Status bar showing: files scanned, duplicates found, space recoverable

### Day 7: Threading & UX Polish

- [ ] Run scanner in background thread
- [ ] Progress updates during scan:
  - "Scanning files..." (count)
  - "Comparing sizes..."
  - "Hashing files..." (with progress %)
- [ ] Cancel button for long scans
- [ ] Error handling with user-friendly messages

---

## Phase 4: Testing & Optimization

**Duration:** 1-2 Days

### Day 8: Stress Testing

- [ ] Create test dataset generator (10,000+ files)
- [ ] Profile memory usage during large scans
- [ ] Optimize batch sizes for SQLite inserts
- [ ] Test edge cases:
  - Empty folders
  - Permission denied files
  - Very large files (>1GB)
  - Unicode filenames
  - Network paths

### Day 9: Bug Fixes & Polish

- [ ] Fix any issues from stress testing
- [ ] Add keyboard shortcuts (Ctrl+A, Delete, etc.)
- [ ] Implement "Recent Folders" dropdown
- [ ] Add settings persistence (last folder, window size)

---

## Phase 5: Packaging & Distribution

**Duration:** 1 Day

### Day 10: Build Executable

- [ ] Create app icon (`icon.ico`)
- [ ] Configure PyInstaller/auto-py-to-exe:
  ```bash
  pyinstaller --onefile --windowed --icon=assets/icon.ico --name=PyDupe src/main.py
  ```
- [ ] Test `.exe` on clean Windows machine
- [ ] Create `README.md` with:
  - Features list
  - Screenshots
  - Installation instructions
  - Usage guide

---

## Milestones Checklist

| Milestone | Target | Status |
|-----------|--------|--------|
| Scanner finds duplicates in terminal | Day 2 | ⬜ |
| SQLite stores 100k+ files | Day 3 | ⬜ |
| GUI displays results | Day 5 | ⬜ |
| Safe delete to Recycle Bin works | Day 6 | ⬜ |
| Handles 100k files without crash | Day 8 | ⬜ |
| Standalone .exe runs on Windows | Day 10 | ⬜ |

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Memory overflow on large scans | Use SQLite + generators, never load all files in memory |
| UI freeze during scan | Background threading with progress callbacks |
| Accidental file deletion | `send2trash` only, confirmation dialogs, "undo" via Recycle Bin |
| Slow hashing on large files | Partial hash filter first, chunk reading for full hash |
| PyInstaller issues with Flet | Test early (Day 7), check Flet packaging docs |
