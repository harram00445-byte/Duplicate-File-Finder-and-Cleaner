"""
Week 5 - Phase 5 (Automation / DSA) + GUI
Student   : Harram Noor
Reg No    : Mtech-PY26007
Task      : Duplicate File Finder & Cleaner
Concept   : Automation + Hashing (DSA: Hash Map)
GUI       : Tkinter  (built into every standard Python install -
             nothing extra to pip install, so it will not throw
             "No module named ..." errors)
Level     : Advanced

Description
-----------
This tool scans a chosen directory (including all sub-folders), calculates
an MD5 hash for every file, and groups files that share the same hash
inside a hash map (Python dict). Files landing in the same group are
byte-for-byte duplicates. The GUI lets you browse the results in a tree,
tick the duplicate copies you want to remove, and delete them safely
(one "ORIGINAL" per group is always kept and cannot be deleted).

Scanning runs on a background thread (threading module), so the window
never freezes while thousands of files are being hashed.
"""

import os
import sys
import hashlib
import threading
import queue
from collections import defaultdict

import tkinter as tk
from tkinter import ttk, filedialog, messagebox


# --------------------------------------------------------------------------
# Core automation logic (kept separate from the GUI on purpose so it can be
# unit-tested / reused on its own).
# --------------------------------------------------------------------------
def hash_file(path, block_size=65536):
    """Return the MD5 hash of a file's content, reading it in chunks so
    even large files do not need to be loaded fully into memory."""
    md5 = hashlib.md5()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(block_size), b""):
                md5.update(chunk)
    except (PermissionError, OSError):
        return None
    return md5.hexdigest()


def collect_all_files(root_folder):
    """Walk the directory tree and return a list of every file path."""
    all_files = []
    for current_dir, _sub_dirs, files in os.walk(root_folder):
        for name in files:
            all_files.append(os.path.join(current_dir, name))
    return all_files


def find_duplicate_groups(file_paths, progress_callback=None):
    """
    Build a hash map:  { md5_hash : [file_path, file_path, ...] }
    Only hashes that map to 2+ files are duplicate groups.
    progress_callback(done, total) is called after every file, if given.
    """
    hash_map = defaultdict(list)
    total = len(file_paths)

    for index, path in enumerate(file_paths, start=1):
        file_hash = hash_file(path)
        if file_hash is not None:
            hash_map[file_hash].append(path)
        if progress_callback:
            progress_callback(index, total)

    duplicate_groups = {h: paths for h, paths in hash_map.items() if len(paths) > 1}
    return duplicate_groups


# --------------------------------------------------------------------------
# Main application
# --------------------------------------------------------------------------
class DuplicateFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Duplicate File Finder & Cleaner  |  Harram Noor  |  Week 5")
        self.root.geometry("880x600")
        self.root.minsize(700, 480)

        self.selected_folder = ""
        self.duplicate_groups = {}
        self.item_to_path = {}          # tree item id -> file path
        self.checked_items = set()      # tree item ids currently checked
        self.original_items = set()     # tree item ids that are "ORIGINAL"

        # Thread-safe queue used by the worker thread to talk to the GUI
        self.msg_queue = queue.Queue()

        self._build_ui()
        self.root.after(100, self._poll_queue)

    # ---------------------------------------------------------- UI layout
    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(
            outer, text="Duplicate File Finder & Cleaner",
            font=("Segoe UI", 16, "bold")
        )
        title.pack(anchor="w")

        subtitle = ttk.Label(
            outer,
            text="Automation + Hashing (DSA: Hash Map)  —  Student: Harram Noor",
            foreground="#666666"
        )
        subtitle.pack(anchor="w", pady=(0, 10))

        # Folder picker row
        picker_row = ttk.Frame(outer)
        picker_row.pack(fill="x", pady=(0, 8))

        self.folder_var = tk.StringVar(value="No folder selected")
        folder_label = ttk.Label(
            picker_row, textvariable=self.folder_var, relief="solid",
            padding=6, anchor="w"
        )
        folder_label.pack(side="left", fill="x", expand=True)

        browse_btn = ttk.Button(picker_row, text="Browse Folder...", command=self.browse_folder)
        browse_btn.pack(side="left", padx=(8, 0))

        # Action row
        action_row = ttk.Frame(outer)
        action_row.pack(fill="x", pady=(0, 8))

        self.scan_btn = ttk.Button(
            action_row, text="Scan for Duplicates", command=self.start_scan, state="disabled"
        )
        self.scan_btn.pack(side="left")

        self.select_all_var = tk.BooleanVar(value=False)
        select_all_chk = ttk.Checkbutton(
            action_row, text="Select all duplicate copies",
            variable=self.select_all_var, command=self.toggle_select_all
        )
        select_all_chk.pack(side="left", padx=(16, 0))

        self.delete_btn = tk.Button(
            action_row, text="Delete Selected", command=self.delete_selected,
            bg="#d9534f", fg="white", font=("Segoe UI", 9, "bold"),
            state="disabled", relief="flat", padx=10, pady=4
        )
        self.delete_btn.pack(side="right")

        # Progress bar
        self.progress = ttk.Progressbar(outer, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 8))

        # Results tree
        tree_frame = ttk.Frame(outer)
        tree_frame.pack(fill="both", expand=True)

        columns = ("status", "size", "path")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings")
        self.tree.heading("#0", text="File / Group")
        self.tree.heading("status", text="Status (click row to check/uncheck)")
        self.tree.heading("size", text="Size (KB)")
        self.tree.heading("path", text="Full Path")
        self.tree.column("#0", width=260)
        self.tree.column("status", width=220)
        self.tree.column("size", width=90, anchor="center")
        self.tree.column("path", width=260)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<Button-1>", self.on_tree_click)

        # Status bar
        self.status_var = tk.StringVar(value="Select a folder to begin.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w", padding=4)
        status_bar.pack(fill="x", side="bottom")

    # ---------------------------------------------------------- Actions
    def browse_folder(self):
        folder = filedialog.askdirectory(title="Select Folder to Scan")
        if folder:
            self.selected_folder = folder
            self.folder_var.set(folder)
            self.scan_btn.config(state="normal")
            self.tree.delete(*self.tree.get_children())
            self.delete_btn.config(state="disabled")
            self.progress["value"] = 0
            self.status_var.set("Ready to scan.")

    def start_scan(self):
        if not self.selected_folder:
            return

        self.tree.delete(*self.tree.get_children())
        self.item_to_path.clear()
        self.checked_items.clear()
        self.original_items.clear()
        self.progress["value"] = 0
        self.scan_btn.config(state="disabled")
        self.delete_btn.config(state="disabled")
        self.status_var.set("Scanning... hashing files, please wait.")

        worker = threading.Thread(target=self._scan_worker, args=(self.selected_folder,), daemon=True)
        worker.start()

    def _scan_worker(self, root_folder):
        """Runs on a background thread. Only communicates back to the GUI
        through the thread-safe queue -- never touches Tk widgets directly."""
        try:
            files = collect_all_files(root_folder)
            if not files:
                self.msg_queue.put(("done", {}))
                return

            def report(done, total):
                self.msg_queue.put(("progress", (done, total)))

            duplicates = find_duplicate_groups(files, progress_callback=report)
            self.msg_queue.put(("done", duplicates))
        except Exception as exc:
            self.msg_queue.put(("error", str(exc)))

    def _poll_queue(self):
        """Runs on the main GUI thread, checks for messages from the worker."""
        try:
            while True:
                kind, payload = self.msg_queue.get_nowait()
                if kind == "progress":
                    done, total = payload
                    percent = int((done / total) * 100) if total else 0
                    self.progress["value"] = percent
                    self.status_var.set(f"Hashing files... {done}/{total}")
                elif kind == "done":
                    self.on_scan_finished(payload)
                elif kind == "error":
                    self.scan_btn.config(state="normal")
                    messagebox.showerror("Scan Error", f"Something went wrong:\n{payload}")
                    self.status_var.set("Scan failed.")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def on_scan_finished(self, duplicate_groups):
        self.duplicate_groups = duplicate_groups
        self.scan_btn.config(state="normal")
        self.progress["value"] = 100
        self.populate_tree()

        if not duplicate_groups:
            self.status_var.set("Scan complete. No duplicate files found.")
            messagebox.showinfo("Scan Complete", "No duplicate files were found.")
        else:
            total_dupes = sum(len(paths) - 1 for paths in duplicate_groups.values())
            self.status_var.set(
                f"Scan complete. {len(duplicate_groups)} duplicate group(s), "
                f"{total_dupes} removable copy/copies. Click a row's Status "
                f"cell to check/uncheck it."
            )
            self.delete_btn.config(state="normal")

    def populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.item_to_path.clear()
        self.checked_items.clear()
        self.original_items.clear()

        for group_index, (file_hash, paths) in enumerate(self.duplicate_groups.items(), start=1):
            group_id = self.tree.insert(
                "", "end",
                text=f"Group {group_index}  ({len(paths)} identical files)",
                values=("", "", file_hash[:10] + "...")
            )

            for i, path in enumerate(paths):
                try:
                    size_kb = round(os.path.getsize(path) / 1024, 1)
                except OSError:
                    size_kb = 0

                is_original = (i == 0)
                status_text = "ORIGINAL (kept)" if is_original else "[x] Duplicate - checked"
                child_id = self.tree.insert(
                    group_id, "end",
                    text=os.path.basename(path),
                    values=(status_text, size_kb, path)
                )
                self.item_to_path[child_id] = path
                if is_original:
                    self.original_items.add(child_id)
                else:
                    self.checked_items.add(child_id)  # pre-checked by default

            self.tree.item(group_id, open=True)

    def on_tree_click(self, event):
        """Clicking the Status column of a duplicate row toggles its check state."""
        region = self.tree.identify_region(event.x, event.y)
        if region != "cell":
            return
        column = self.tree.identify_column(event.x)
        item_id = self.tree.identify_row(event.y)

        if column != "#1" or item_id not in self.item_to_path:
            return  # only the "status" column on a real file row is clickable
        if item_id in self.original_items:
            return  # can never uncheck/delete the original

        if item_id in self.checked_items:
            self.checked_items.discard(item_id)
            self.tree.set(item_id, "status", "[ ] Duplicate - unchecked")
        else:
            self.checked_items.add(item_id)
            self.tree.set(item_id, "status", "[x] Duplicate - checked")

    def toggle_select_all(self):
        select_all = self.select_all_var.get()
        for item_id, _path in self.item_to_path.items():
            if item_id in self.original_items:
                continue
            if select_all:
                self.checked_items.add(item_id)
                self.tree.set(item_id, "status", "[x] Duplicate - checked")
            else:
                self.checked_items.discard(item_id)
                self.tree.set(item_id, "status", "[ ] Duplicate - unchecked")

    def delete_selected(self):
        paths_to_delete = [self.item_to_path[i] for i in self.checked_items if i in self.item_to_path]

        if not paths_to_delete:
            messagebox.showinfo("Nothing Selected", "No duplicate files are checked for deletion.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"You are about to permanently delete {len(paths_to_delete)} file(s).\n"
            "This action cannot be undone. Continue?"
        )
        if not confirm:
            return

        deleted, failed = 0, 0
        for path in paths_to_delete:
            try:
                os.remove(path)
                deleted += 1
            except OSError:
                failed += 1

        self.status_var.set(f"Deleted {deleted} file(s). Failed: {failed}.")
        messagebox.showinfo("Cleanup Finished", f"Deleted {deleted} file(s).\nFailed: {failed}.")

        # Re-scan the same folder so the tree reflects the current disk state
        self.start_scan()


# --------------------------------------------------------------------------
def main():
    root = tk.Tk()
    app = DuplicateFinderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
