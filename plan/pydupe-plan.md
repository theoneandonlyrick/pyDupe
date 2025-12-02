# PyDupe Development Plan

## Part 1: Functional Requirements Document (FRD)

### 1. Core Functionalities

#### 1.1 Scanning Engine

- **Input:** User selects a "Target Folder" via native Windows folder picker
- **Logic (The "Funnel" Strategy):**
  - **Step 1 (Fast):** Group files by file size (unique size → ignore)
  - **Step 2 (Medium):** Hash first 4KB of files with matching sizes (unique partial hash → ignore)
  - **Step 3 (Slow):** Full file hash (MD5/SHA256) only for remaining candidates
- **Output:** List of file groups with identical hashes

#### 1.2 Results Interface

- **Display:** Table/list view showing duplicate groups
- **Columns:** Filename, Path, Size, Match % (100% for MVP)
- **Auto-Selection:** "Mark All Except One" button (keeps oldest file by creation date)

#### 1.3 Action Module

- **Safety First:** Delete button uses `send2trash` library → moves to Recycle Bin
- **Open Folder:** Right-click "Show in Explorer" to verify files before deleting

### 2. Non-Functional Requirements

- **Performance:** Handle 100,000+ files without RAM crash (use SQLite for file lists)
- **Usability:** Simple "One-Click" scan interface
- **Compatibility:** Standalone `.exe` on Windows 10/11 (no Python required)

---

## Part 2: Development Plan

> Solo developer timeline

### Phase 1: The "Brain" (Core Logic Script)

**Duration:** 1-2 Days  
**Goal:** Terminal script that finds duplicates and prints them

1. **Setup Environment:**
   ```bash
   pip install send2trash
   ```

2. **Write the Scanner (`scanner.py`):**
   - `walk_folder(path)` function that yields file paths
   - Implement "Funnel Strategy" (Size → Partial Hash → Full Hash)
   - Store results in dict or SQLite: `{ "hash123": ["fileA.jpg", "fileB.jpg"] }`

### Phase 2: The "Face" (GUI with Flet)

**Duration:** 3-5 Days  
**Goal:** Window with clickable buttons instead of terminal commands

1. **Install Flet:**
   ```bash
   pip install flet
   ```

2. **Build Layout:**
   - Row 1: Text field (Selected Path) + "Browse" button
   - Row 2: Big "SCAN" button
   - Row 3: DataTable widget for results

3. **Connect Logic:**
   - SCAN button triggers `scanner.py` function
   - **Crucial:** Run scan in separate thread to prevent UI freeze

### Phase 3: The "Safety" (Actions & Testing)

**Duration:** 2 Days  
**Goal:** Prevent accidental deletion of important files

1. **Implement `send2trash`:**
   - Map "Delete" button to `send2trash(filepath)`

2. **Reference File Logic:**
   - Sorting algorithm identifies "Original" (oldest creation date or shortest path)
   - Uncheck original, check all others for deletion

3. **Stress Test:**
   - Create folder with 10,000 dummy files
   - Run app and verify no crashes

### Phase 4: Packaging (The .exe)

**Duration:** 1 Day  
**Goal:** Make it shareable

1. **Icon:** Create `.ico` file (use free icon generator)

2. **Build:**
   ```bash
   pip install auto-py-to-exe
   auto-py-to-exe
   ```
   - Select `main.py`
   - Add Flet assets if needed (check Flet docs for PyInstaller packaging)

3. **Output:** `PyDupe.exe`