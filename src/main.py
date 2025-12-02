"""PyDupe - Duplicate File Finder GUI."""

import threading
import flet as ft
from send2trash import send2trash

from scanner import find_duplicates
from database import save_duplicates, get_duplicate_groups, delete_file_record, get_stats
from utils import format_size, format_date, open_in_explorer


class PyDupeApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "PyDupe - Duplicate File Finder"
        self.page.window.width = 1000
        self.page.window.height = 700
        self.page.padding = 20
        
        # State
        self.selected_path = ""
        self.selected_files: dict[int, str] = {}  # file_id -> path
        self.scanning = False
        
        # Build UI
        self.build_ui()
        self.page.update()
    
    def build_ui(self):
        """Build the main UI layout."""
        # Header - Folder selection
        self.path_field = ft.TextField(
            label="Target Folder",
            read_only=True,
            expand=True,
            border_radius=8,
        )
        
        self.browse_btn = ft.ElevatedButton(
            "Browse",
            icon=ft.Icons.FOLDER_OPEN,
            on_click=self.pick_folder,
        )
        
        header_row = ft.Row(
            [self.path_field, self.browse_btn],
            alignment=ft.MainAxisAlignment.START,
        )
        
        # Filters row
        self.min_size_field = ft.TextField(
            label="Min Size (KB)",
            value="0",
            width=120,
            border_radius=8,
            input_filter=ft.NumbersOnlyInputFilter(),
        )
        
        self.ext_field = ft.TextField(
            label="File Types (e.g. jpg,png,mp4)",
            hint_text="Leave empty for all files",
            width=300,
            border_radius=8,
        )
        
        filter_row = ft.Row(
            [
                ft.Icon(ft.Icons.FILTER_ALT, color=ft.Colors.GREY_600),
                ft.Text("Filters:", weight=ft.FontWeight.W_500),
                self.min_size_field,
                self.ext_field,
            ],
            alignment=ft.MainAxisAlignment.START,
            spacing=10,
        )
        
        # Scan button and progress
        self.scan_btn = ft.ElevatedButton(
            "SCAN FOR DUPLICATES",
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.BLUE_700,
                color=ft.Colors.WHITE,
                padding=20,
            ),
            on_click=self.start_scan,
            disabled=True,
        )
        
        self.progress_bar = ft.ProgressBar(visible=False, width=400)
        self.progress_text = ft.Text("", size=12, color=ft.Colors.GREY_600)
        
        scan_row = ft.Row(
            [self.scan_btn, self.progress_bar, self.progress_text],
            alignment=ft.MainAxisAlignment.CENTER,
        )
        
        # Results area
        self.results_column = ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=10,
        )
        
        results_container = ft.Container(
            content=self.results_column,
            border=ft.border.all(1, ft.Colors.GREY_400),
            border_radius=8,
            padding=10,
            expand=True,
        )
        
        # Action buttons
        self.mark_btn = ft.ElevatedButton(
            "Mark All Except Oldest",
            icon=ft.Icons.CHECK_BOX,
            on_click=self.mark_all_except_oldest,
            disabled=True,
        )
        
        self.delete_btn = ft.ElevatedButton(
            "Delete Selected",
            icon=ft.Icons.DELETE,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.RED_700,
                color=ft.Colors.WHITE,
            ),
            on_click=self.delete_selected,
            disabled=True,
        )
        
        self.stats_text = ft.Text("", size=12)
        
        action_row = ft.Row(
            [self.mark_btn, self.delete_btn, ft.Container(expand=True), self.stats_text],
            alignment=ft.MainAxisAlignment.START,
        )
        
        # Main layout
        self.page.add(
            ft.Column(
                [
                    header_row,
                    filter_row,
                    ft.Divider(),
                    scan_row,
                    ft.Divider(),
                    results_container,
                    ft.Divider(),
                    action_row,
                ],
                expand=True,
                spacing=10,
            )
        )
    
    async def pick_folder(self, e):
        """Open folder picker dialog."""
        picker = ft.FilePicker(on_result=self.folder_picked)
        self.page.overlay.append(picker)
        self.page.update()
        picker.get_directory_path(dialog_title="Select folder to scan")
    
    def folder_picked(self, e: ft.FilePickerResultEvent):
        """Handle folder selection."""
        if e.path:
            self.selected_path = e.path
            self.path_field.value = e.path
            self.scan_btn.disabled = False
            self.page.update()
    
    def start_scan(self, e):
        """Start scanning in background thread."""
        if self.scanning or not self.selected_path:
            return
        
        self.scanning = True
        self.scan_btn.disabled = True
        self.progress_bar.visible = True
        self.progress_bar.value = None  # Indeterminate
        self.results_column.controls.clear()
        self.selected_files.clear()
        self.page.update()
        
        # Run scan in background
        thread = threading.Thread(target=self.run_scan, daemon=True)
        thread.start()
    
    def get_filter_values(self) -> tuple[int, set[str] | None]:
        """Parse filter values from UI fields."""
        # Min size in bytes (input is KB)
        try:
            min_size = int(self.min_size_field.value or "0") * 1024
        except ValueError:
            min_size = 0
        
        # Extensions
        ext_text = self.ext_field.value.strip() if self.ext_field.value else ""
        if ext_text:
            extensions = {e.strip().lower().lstrip('.') for e in ext_text.split(',') if e.strip()}
        else:
            extensions = None
        
        return min_size, extensions
    
    def run_scan(self):
        """Execute scan (runs in background thread)."""
        def progress_callback(stage: str, current: int, total: int):
            self.progress_text.value = f"{stage} ({current})"
            if total > 0 and current > 0:
                self.progress_bar.value = current / total
            self.page.update()
        
        # Get filter values
        min_size, extensions = self.get_filter_values()
        
        try:
            # Find duplicates with filters
            duplicates = find_duplicates(
                self.selected_path, 
                progress_callback,
                min_size=min_size,
                extensions=extensions,
            )
            
            # Save to database
            self.progress_text.value = "Saving results..."
            self.page.update()
            save_duplicates(duplicates)
            
            # Update UI
            self.display_results()
            
        except Exception as ex:
            self.progress_text.value = f"Error: {ex}"
            self.scanning = False
            self.scan_btn.disabled = False
            self.progress_bar.visible = False
            self.page.update()
    
    def display_results(self):
        """Display scan results in the UI."""
        self.results_column.controls.clear()
        groups = get_duplicate_groups()
        
        if not groups:
            self.results_column.controls.append(
                ft.Text("No duplicates found!", size=16, color=ft.Colors.GREEN_700)
            )
        else:
            for group_id, hash_value, files in groups:
                group_card = self.create_group_card(group_id, hash_value, files)
                self.results_column.controls.append(group_card)
        
        # Update stats
        stats = get_stats()
        self.stats_text.value = (
            f"Groups: {stats['total_groups']} | "
            f"Files: {stats['total_files']} | "
            f"Recoverable: {format_size(stats['recoverable_bytes'])}"
        )
        
        self.scanning = False
        self.scan_btn.disabled = False
        self.progress_bar.visible = False
        self.progress_text.value = ""
        self.mark_btn.disabled = len(groups) == 0
        self.update_delete_button()
        self.page.update()
        
        # Show completion notification
        self.show_scan_summary(stats, len(groups))
    
    def show_scan_summary(self, stats: dict, group_count: int):
        """Show a summary dialog when scan completes."""
        if group_count == 0:
            title = "Scan Complete - No Duplicates"
            icon = ft.Icons.CHECK_CIRCLE
            icon_color = ft.Colors.GREEN_700
            message = "Great news! No duplicate files were found in the selected folder."
        else:
            title = "Scan Complete - Duplicates Found"
            icon = ft.Icons.WARNING_AMBER
            icon_color = ft.Colors.ORANGE_700
            message = (
                f"Found {stats['total_files']} duplicate files in {group_count} groups.\n\n"
                f"You can recover {format_size(stats['recoverable_bytes'])} of disk space "
                f"by deleting the duplicates."
            )
        
        def close_dialog(e):
            dialog.open = False
            self.page.update()
        
        dialog = ft.AlertDialog(
            modal=False,
            title=ft.Row(
                [
                    ft.Icon(icon, color=icon_color, size=28),
                    ft.Text(title, weight=ft.FontWeight.BOLD),
                ],
                spacing=10,
            ),
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(message, size=14),
                        ft.Divider(),
                        ft.Row(
                            [
                                ft.Column([
                                    ft.Text("Duplicate Groups", size=12, color=ft.Colors.GREY_600),
                                    ft.Text(str(group_count), size=20, weight=ft.FontWeight.BOLD),
                                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                ft.Column([
                                    ft.Text("Total Files", size=12, color=ft.Colors.GREY_600),
                                    ft.Text(str(stats['total_files']), size=20, weight=ft.FontWeight.BOLD),
                                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                ft.Column([
                                    ft.Text("Recoverable Space", size=12, color=ft.Colors.GREY_600),
                                    ft.Text(format_size(stats['recoverable_bytes']), size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_700),
                                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        ),
                    ],
                    spacing=10,
                    tight=True,
                ),
                width=400,
                padding=10,
            ),
            actions=[
                ft.ElevatedButton("OK", on_click=close_dialog),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        
        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()
    
    def create_group_card(self, group_id: int, hash_value: str, files) -> ft.Card:
        """Create a card for a duplicate group."""
        file_rows = []
        
        for i, file in enumerate(files):
            is_oldest = i == 0  # Files are sorted by created date
            
            checkbox = ft.Checkbox(
                value=False,
                data={"id": file.id, "path": file.path},
                on_change=self.toggle_file_selection,
            )
            
            row = ft.Row(
                [
                    checkbox,
                    ft.Icon(
                        ft.Icons.STAR if is_oldest else ft.Icons.COPY,
                        color=ft.Colors.AMBER_700 if is_oldest else ft.Colors.GREY_500,
                        size=16,
                        tooltip="Original (oldest)" if is_oldest else "Duplicate",
                    ),
                    ft.Text(file.name, weight=ft.FontWeight.W_500, expand=True),
                    ft.Text(format_size(file.size), color=ft.Colors.GREY_600, width=80),
                    ft.Text(format_date(file.created), color=ft.Colors.GREY_600, width=120),
                    ft.IconButton(
                        icon=ft.Icons.FOLDER_OPEN,
                        icon_size=16,
                        tooltip="Show in Explorer",
                        data=file.path,
                        on_click=self.show_in_explorer,
                    ),
                ],
                spacing=5,
            )
            
            # Full path on hover/tooltip
            row_container = ft.Container(
                content=row,
                tooltip=file.path,
                padding=ft.padding.symmetric(vertical=2),
            )
            file_rows.append(row_container)
        
        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.CONTENT_COPY, size=14, color=ft.Colors.BLUE_700),
                                ft.Text(
                                    f"Group {group_id} ({len(files)} files)",
                                    weight=ft.FontWeight.BOLD,
                                    size=13,
                                ),
                                ft.Text(
                                    f"Hash: {hash_value[:12]}...",
                                    size=11,
                                    color=ft.Colors.GREY_500,
                                ),
                            ],
                            spacing=10,
                        ),
                        ft.Divider(height=1),
                        *file_rows,
                    ],
                    spacing=5,
                ),
                padding=10,
            ),
        )
    
    def toggle_file_selection(self, e):
        """Handle checkbox toggle."""
        file_id = e.control.data["id"]
        file_path = e.control.data["path"]
        
        if e.control.value:
            self.selected_files[file_id] = file_path
        else:
            self.selected_files.pop(file_id, None)
        
        self.update_delete_button()
        self.page.update()
    
    def update_delete_button(self):
        """Update delete button state."""
        count = len(self.selected_files)
        self.delete_btn.disabled = count == 0
        self.delete_btn.text = f"Delete Selected ({count})" if count > 0 else "Delete Selected"
    
    def mark_all_except_oldest(self, e):
        """Mark all files except the oldest in each group for deletion."""
        self.selected_files.clear()
        
        for control in self.results_column.controls:
            if isinstance(control, ft.Card):
                card_content = control.content.content
                file_rows = card_content.controls[2:]  # Skip header and divider
                
                for i, row_container in enumerate(file_rows):
                    row = row_container.content
                    checkbox = row.controls[0]
                    
                    if i == 0:  # Oldest file - uncheck
                        checkbox.value = False
                    else:  # Duplicates - check
                        checkbox.value = True
                        self.selected_files[checkbox.data["id"]] = checkbox.data["path"]
        
        self.update_delete_button()
        self.page.update()
    
    def delete_selected(self, e):
        """Delete selected files to Recycle Bin."""
        if not self.selected_files:
            return
        
        # Confirmation dialog
        def close_dialog(e):
            dialog.open = False
            self.page.update()
        
        def confirm_delete(e):
            dialog.open = False
            self.page.update()
            self.perform_delete()
        
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirm Delete"),
            content=ft.Text(
                f"Move {len(self.selected_files)} file(s) to Recycle Bin?\n\n"
                "You can restore them from the Recycle Bin if needed."
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dialog),
                ft.ElevatedButton(
                    "Delete",
                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
                    on_click=confirm_delete,
                ),
            ],
        )
        
        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()
    
    def perform_delete(self):
        """Actually delete the selected files."""
        deleted_count = 0
        errors = []
        
        for file_id, file_path in list(self.selected_files.items()):
            try:
                send2trash(file_path)
                delete_file_record(file_id)
                deleted_count += 1
            except Exception as ex:
                errors.append(f"{file_path}: {ex}")
        
        self.selected_files.clear()
        
        # Show result
        if errors:
            msg = f"Deleted {deleted_count} files. Errors:\n" + "\n".join(errors[:5])
        else:
            msg = f"Successfully moved {deleted_count} file(s) to Recycle Bin"
        
        snack = ft.SnackBar(content=ft.Text(msg), duration=4000)
        self.page.overlay.append(snack)
        snack.open = True
        
        # Refresh results
        self.display_results()
    
    def show_in_explorer(self, e):
        """Open file location in Explorer."""
        path = e.control.data
        open_in_explorer(path)


def main(page: ft.Page):
    PyDupeApp(page)


if __name__ == "__main__":
    ft.app(target=main)
