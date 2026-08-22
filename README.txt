====================================================================
 Week 5 - Phase 5 (Automation / DSA) + GUI
 Student : Harram Noor   (Reg No: Mtech-PY26007)
 Task    : Duplicate File Finder & Cleaner
 Concept : Automation + Hashing (DSA: Hash Map)
 GUI     : Tkinter  (built into Python - nothing to pip install)
 Level   : Advanced
====================================================================

WHY TKINTER (no PyQt5 install errors)
-----------------------
Tkinter comes bundled with the standard Python installer for Windows
and macOS, so there is nothing extra to install and nothing that can
fail with "No module named PyQt5" or DLL/platform-plugin errors.
Just install Python from python.org (make sure "tcl/tk and IDLE" is
checked during setup, which is the default) and this program runs.

WHAT THIS PROGRAM DOES
-----------------------
1. You pick any folder on your computer.
2. The app walks through that folder AND every sub-folder inside it.
3. Every file is read and turned into an MD5 hash (a short fingerprint
   of its content).
4. All hashes are stored in a hash map (Python dictionary). Any hash
   that appears more than once means those files are exact duplicates.
5. Results are shown in a tree: one group per set of duplicates.
   The first file in each group is marked "ORIGINAL (kept)" and can
   never be deleted; the rest start pre-checked as "Duplicate".
6. Click the Status cell of any duplicate row to check/uncheck it,
   then click "Delete Selected" to remove the checked copies (a
   confirmation box appears first).
7. Scanning runs on a background thread (Python's threading module),
   so the window never freezes even on folders with thousands of files.

HOW TO RUN IN VS CODE
-----------------------
1. Unzip this folder anywhere on your PC.
2. Open the folder in VS Code:  File > Open Folder...
3. Make sure Python is installed (Tkinter comes with it automatically
   on Windows/macOS). Check by opening a terminal in VS Code and
   running:
        python --version
4. Install the "Python" extension in VS Code if you haven't already
   (Extensions tab, search "Python", install the Microsoft one), then
   select an interpreter with Ctrl+Shift+P -> "Python: Select Interpreter".
5. Run the app - any of these three ways works:
   - Open main.py and press F5 / the Run button
   - Right-click main.py in the Explorer > "Run Python File in Terminal"
   - Type in the terminal:  python main.py

6. The GUI window will open. Click "Browse Folder...", then
   "Scan for Duplicates".

FILES IN THIS ZIP
-----------------------
main.py                          -> run THIS file to launch the app
duplicate_file_finder_tkinter.py -> the GUI application code
                                     (imported by main.py)
sample_test_files/                -> a ready-made folder with duplicate
                                     files so you can test the "Scan for
                                     Duplicates" button immediately
                                     (3 identical copies of a report +
                                     1 unique file)
.gitignore                        -> ignores __pycache__/ and .vscode/
README.txt                        -> this file

QUICK TEST
-----------------------
After running the app, click "Browse Folder..." and select the
"sample_test_files" folder that came with this zip, then click
"Scan for Duplicates". You should see 1 duplicate group with 3 files
(report_v1.txt, report_v1_copy.txt, subfolder/report_backup.txt) and
unique_notes.txt left out since it has different content.

TROUBLESHOOTING
-----------------------
- "python is not recognized"  -> Python isn't installed or not on PATH.
  Reinstall from python.org and tick "Add python.exe to PATH".
- "No module named tkinter" (rare, mostly on Linux) -> run:
      sudo apt-get install python3-tk
  Windows/macOS installs from python.org already include it.
- If VS Code runs the wrong Python, click the interpreter version in
  the bottom-right status bar and pick the correct one.

This file was syntax-checked and its GUI logic (window build, duplicate
grouping, check/uncheck, select-all) was test-run before packaging.
