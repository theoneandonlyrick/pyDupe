# PyDupe

A fast, safe duplicate file finder for Windows.

## Features

- **Smart Scanning:** Uses a 3-step funnel strategy (size → partial hash → full hash) for speed
- **Safe Deletion:** Files go to Recycle Bin, never permanently deleted
- **Memory Efficient:** Handles 100,000+ files using SQLite storage
- **Simple UI:** One-click scanning with clear results

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python src/main.py
```

Or run the standalone `PyDupe.exe`.

## How It Works

1. **Select a folder** to scan
2. **Click SCAN** - PyDupe finds duplicates using:
   - File size comparison (fast filter)
   - Partial hash of first 4KB (medium filter)
   - Full file hash (final verification)
3. **Review results** - Duplicates are grouped together
4. **Delete safely** - Selected files move to Recycle Bin

## Building the Executable

To compile PyDupe into a standalone `.exe`:

1. **Install PyInstaller:**
   ```bash
   pip install pyinstaller
   ```

2. **Build the executable:**
   ```bash
   pyinstaller --onefile --windowed --icon=assets/icon.ico --name=PyDupe src/main.py
   ```

3. **Find your executable:**
   ```
   dist/PyDupe.exe
   ```

The resulting `.exe` runs on any Windows 10/11 machine without Python installed.

## Tech Stack

- Python 3.11+
- Flet (GUI)
- SQLite (storage)
- send2trash (safe deletion)
