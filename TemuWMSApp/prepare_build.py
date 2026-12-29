from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected one patch point, found {count}: {old[:90]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    app_path = ROOT / "app.py"
    norm_path = ROOT / "normalize.py"
    replace_once(app_path, "import json\nimport os\n", "import csv\nimport json\nimport os\n")
    replace_once(app_path, "from tkinter import ttk\n", "from tkinter import filedialog, ttk\n")
    replace_once(app_path, 'APP_NAME = "Conso Dashboard"', 'APP_NAME = "Temu WMS"')
    replace_once(app_path, '"WMSConsolidationDesktop"', '"TemuWMSDesktop"')
    replace_once(app_path, 'text="CONSO DASHBOARD"', 'text="TEMU WMS DASHBOARD"')

    replace_once(
        app_path,
        '        self.last_capture = "—"\n        self.language = tk.StringVar(value=self.config.get("language", "RU"))',
        '        self.last_capture = "—"\n'
        '        self.search_var = tk.StringVar(value="")\n'
        '        self._detail_sort_column = "age"\n'
        '        self._detail_sort_reverse = True\n'
        '        self.visible_records: list[dict[str, Any]] = []\n'
        '        self.language = tk.StringVar(value=self.config.get("language", "RU"))',
    )

    replace_once(
        app_path,
        '        self.refresh_button.pack(side="left")\n',
        '        self.refresh_button.pack(side="left")\n'
        '\n'
        '        self.search_label = tk.Label(toolbar, text=self._search_caption(), bg=PALETTE["panel"],\n'
        '                                     fg=PALETTE["muted"], font=("Segoe UI", 9, "bold"))\n'
        '        self.search_label.pack(side="left", padx=(18, 7))\n'
        '        self.search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=25)\n'
        '        self.search_entry.pack(side="left", padx=(0, 8))\n'
        '        self.search_entry.bind("<KeyRelease>", lambda _event: self._render_details())\n'
        '        self.export_button = ttk.Button(toolbar, text="CSV", style="Secondary.TButton", command=self.export_csv)\n'
        '        self.export_button.pack(side="left", padx=(0, 5))\n',
    )

    replace_once(
        app_path,
        '        self.details_scroll = ttk.Scrollbar(details_frame, orient="vertical", command=self.details.yview)\n'
        '        self.details.configure(yscrollcommand=self.details_scroll.set)\n',
        '        self.details_scroll = ttk.Scrollbar(details_frame, orient="vertical", command=self.details.yview)\n'
        '        self.details_xscroll = ttk.Scrollbar(details_frame, orient="horizontal", command=self.details.xview)\n'
        '        self.details.configure(yscrollcommand=self.details_scroll.set, xscrollcommand=self.details_xscroll.set)\n',
    )
    replace_once(
        app_path,
        '        self.details_scroll.pack(side="right", fill="y", padx=(0, 2), pady=2)\n',
        '        self.details_scroll.pack(side="right", fill="y", padx=(0, 2), pady=2)\n'
        '        self.details_xscroll.pack(side="bottom", fill="x", padx=2, pady=(0, 2))\n',
    )

    replace_once(
        app_path,
        '    def _update_language_labels(self) -> None:\n'
        '        self.connect_button.configure(text=self._t("connect"))\n'
        '        self.refresh_button.configure(text=self._t("refresh"))\n',
        '    def _search_caption(self) -> str:\n'
        '        return {"RU": "Поиск", "EN": "Search", "PL": "Szukaj"}.get(self.language.get(), "Search")\n'
        '\n'
        '    def _update_language_labels(self) -> None:\n'
        '        self.connect_button.configure(text=self._t("connect"))\n'
        '        self.refresh_button.configure(text=self._t("refresh"))\n'
        '        self.search_label.configure(text=self._search_caption())\n'
        '        self.export_button.configure(text="CSV")\n',
    )

    old_headings = '''    def _update_detail_headings(self) -> None:
        headings = {
            "tote": self._t("tote"), "warehouse": self._t("warehouse"), "age": self._t("waiting"),
            "subwarehouse": self._t("subwarehouse"), "wave": self._t("wave"), "status": self._t("status"),
        }
        widths = {"tote": 190, "warehouse": 150, "age": 110, "subwarehouse": 160, "wave": 115, "status": 180}
        for col in self.details_columns:
            self.details.heading(col, text=headings[col])
            self.details.column(col, width=widths[col], minwidth=85,
                                anchor="center" if col == "age" else "w", stretch=True)
'''
    new_headings = '''    def _update_detail_headings(self) -> None:
        headings = {
            "tote": self._t("tote"), "warehouse": self._t("warehouse"), "age": self._t("waiting"),
            "subwarehouse": self._t("subwarehouse"), "wave": self._t("wave"), "status": self._t("status"),
        }
        widths = {"tote": 190, "warehouse": 150, "age": 110, "subwarehouse": 160, "wave": 115, "status": 180}
        for col in self.details_columns:
            label = headings.get(col, col)
            if col == self._detail_sort_column:
                label += " ▼" if self._detail_sort_reverse else " ▲"
            self.details.heading(col, text=label, command=lambda c=col: self._sort_detail_column(c))
            self.details.column(col, width=widths.get(col, 155), minwidth=85,
                                anchor="center" if col == "age" else "w", stretch=col in widths)
'''
    replace_once(app_path, old_headings, new_headings)

    old_render = '''    def _render_details(self) -> None:
        self.details.delete(*self.details.get_children())
        for record in sorted(self.records, key=lambda x: float(x.get("age_minutes", 0)), reverse=True)[:500]:
            age_minutes = max(0.0, float(record.get("age_minutes", 0)))
            hours = age_minutes / 60
            severity = age_severity(age_minutes)
            self.details.insert("", "end", values=(record.get("tote", ""), record.get("warehouse", ""),
                                                     f"{hours:.2f} h", record.get("subwarehouse", ""),
                                                     record.get("wave", ""), record.get("status", "")),
                                tags=(severity,))
'''
    new_render = '''    def _sort_detail_column(self, column: str) -> None:
        if self._detail_sort_column == column:
            self._detail_sort_reverse = not self._detail_sort_reverse
        else:
            self._detail_sort_column = column
            self._detail_sort_reverse = column == "age"
        self._render_details()

    def _detail_row_values(self, record: dict[str, Any]) -> list[str]:
        try:
            age_minutes = max(0.0, float(record.get("age_minutes", 0)))
        except (TypeError, ValueError):
            age_minutes = 0.0
        fields = record.get("fields") if isinstance(record.get("fields"), dict) else {}
        canonical = {
            "tote": record.get("tote", ""),
            "warehouse": record.get("warehouse", ""),
            "age": f"{age_minutes / 60:.2f} h",
            "subwarehouse": record.get("subwarehouse", ""),
            "wave": record.get("wave", ""),
            "status": record.get("status", ""),
        }
        return [str(canonical.get(column, fields.get(column, "")) or "") for column in self.details_columns]

    def _render_details(self) -> None:
        if not hasattr(self, "details"):
            return
        self.details.delete(*self.details.get_children())
        standard = ("tote", "warehouse", "age", "subwarehouse", "wave", "status")
        extra = sorted({
            str(key)
            for record in self.records
            for key in (record.get("fields", {}) if isinstance(record.get("fields"), dict) else {})
        }, key=str.casefold)
        self.details_columns = standard + tuple(key for key in extra if key not in standard)
        self.details.configure(columns=self.details_columns, displaycolumns=self.details_columns)
        self._update_detail_headings()

        query = self.search_var.get().strip().casefold()
        sort_column = self._detail_sort_column
        def sort_value(record: dict[str, Any]) -> Any:
            if sort_column == "age":
                try:
                    return float(record.get("age_minutes", 0))
                except (TypeError, ValueError):
                    return -1.0
            if sort_column in standard:
                value = record.get({"tote": "tote", "warehouse": "warehouse",
                                    "subwarehouse": "subwarehouse", "wave": "wave",
                                    "status": "status"}.get(sort_column, sort_column), "")
            else:
                fields = record.get("fields") if isinstance(record.get("fields"), dict) else {}
                value = fields.get(sort_column, "")
            text = str(value or "")
            try:
                return (0, float(text.replace(",", ".")))
            except ValueError:
                return (1, text.casefold())

        ordered = sorted(self.records, key=sort_value, reverse=self._detail_sort_reverse)
        self.visible_records = []
        for record in ordered:
            values = self._detail_row_values(record)
            if query and query not in " ".join(values).casefold():
                continue
            try:
                age_minutes = max(0.0, float(record.get("age_minutes", 0)))
            except (TypeError, ValueError):
                age_minutes = 0.0
            severity = age_severity(age_minutes)
            self.details.insert("", "end", values=values, tags=(severity,))
            self.visible_records.append(record)

    def export_csv(self) -> None:
        if not self.visible_records:
            self.message_var.set("Нет строк для экспорта. Сначала подключись к WMS.")
            return
        path = filedialog.asksaveasfilename(
            title="Экспорт данных WMS",
            defaultextension=".csv",
            filetypes=[("CSV UTF-8", "*.csv"), ("Все файлы", "*.*")],
            initialfile="TemuWMS_export.csv",
        )
        if not path:
            return
        headings = [self.details.heading(col).get("text", col) for col in self.details_columns]
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.writer(stream, delimiter=";")
                writer.writerow(headings)
                for record in self.visible_records:
                    writer.writerow(self._detail_row_values(record))
            self.message_var.set(f"CSV сохранён: {path} · строк: {len(self.visible_records)}")
        except OSError as exc:
            self.message_var.set(f"Не удалось сохранить CSV: {exc}")
'''
    replace_once(app_path, old_render, new_render)
    replace_once(
        app_path,
        '        if not hasattr(self, "details"):\n            return\n        self.details.delete(*self.details.get_children())\n',
        '        if not hasattr(self, "details"):\n            return\n'
        '        _apply_temu_visual_style(self)\n'
        '        table_style = ttk.Style(self)\n'
        '        table_style.configure("TemuWMS.Treeview", background="#FFFFFF", fieldbackground="#FFFFFF",\n'
        '                             foreground="#1D3048", rowheight=36, font=("Segoe UI", 9), borderwidth=0)\n'
        '        table_style.configure("TemuWMS.Treeview.Heading", background="#17324F", foreground="#FFFFFF",\n'
        '                             font=("Segoe UI", 9, "bold"), relief="flat", padding=(12, 12))\n'
        '        table_style.map("TemuWMS.Treeview", background=[("selected", "#DCEAFF")],\n'
        '                        foreground=[("selected", "#17324F")])\n'
        '        table_style.map("TemuWMS.Treeview.Heading", background=[("active", "#24496D")])\n'
        '        self.details.configure(style="TemuWMS.Treeview")\n'
        '        self.details.delete(*self.details.get_children())\n',
    )

    replace_once(normalize_path if False else norm_path, 'import re\n', 'import json\nimport re\n')
    insert_after = '''def flatten_object(obj: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in obj.items():
        name = f"{prefix}.{key}" if prefix else str(key)
        result[norm_key(name.split(".")[-1])] = value
        if isinstance(value, dict):
            for k, v in flatten_object(value).items():
                result.setdefault(k, v)
    return result
'''
    display_helper = insert_after + '''

def display_fields(obj: dict[str, Any], max_fields: int = 120) -> dict[str, str]:
    """Keep the original WMS field names/values for the full details grid; redact secrets."""
    result: dict[str, str] = {}
    sensitive = re.compile(r"password|passwd|token|secret|authorization|cookie|credential|session", re.I)

    def add(value: Any, path: str) -> None:
        if not path or sensitive.search(path):
            return
        if len(result) >= max_fields:
            return
        if isinstance(value, dict):
            if not value:
                result[path] = "{}"
            else:
                for key, child in value.items():
                    add(child, f"{path}.{key}")
        elif isinstance(value, list):
            try:
                rendered = json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)
            except Exception:
                rendered = str(value)
            result[path] = rendered[:1200]
        elif value is None:
            result[path] = ""
        else:
            result[path] = str(value)[:1200]

    for key, value in obj.items():
        add(value, str(key))
        if len(result) >= max_fields:
            break
    return result
'''
    replace_once(norm_path, insert_after, display_helper)

    replace_once(
        norm_path,
        '        "age_minutes": round(max(0.0, age_minutes), 2),\n'
        '        "source": source,\n',
        '        "age_minutes": round(max(0.0, age_minutes), 2),\n'
        '        "fields": display_fields(raw),\n'
        '        "source": source,\n',
    )
    replace_once(
        norm_path,
        '            for field in ("warehouse", "subwarehouse", "wave", "status"):\n'
        '                current_value = merged.get(field)\n',
        '            merged_fields = dict(old.get("fields") or {})\n'
        '            merged_fields.update(row.get("fields") or {})\n'
        '            merged["fields"] = merged_fields\n'
        '            for field in ("warehouse", "subwarehouse", "wave", "status"):\n'
        '                current_value = merged.get(field)\n',
    )

    # Insert a cohesive application-wide palette and ttk theme after PALETTE is defined.
    app_source = app_path.read_text(encoding="utf-8")
    syntax_tree = ast.parse(app_source)
    palette_nodes = []
    for node in syntax_tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "PALETTE" for target in node.targets):
            palette_nodes.append(node)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "PALETTE":
            palette_nodes.append(node)
    if len(palette_nodes) != 1:
        raise SystemExit(f"app.py: expected one PALETTE declaration, found {len(palette_nodes)}")
    palette_line = palette_nodes[0].end_lineno
    theme_source = '''

# Temu WMS visual theme: clean surfaces, deep navy table headings and blue accents.
for _palette_key in tuple(PALETTE):
    _palette_name = str(_palette_key).lower().replace("-", "_").replace(" ", "_")
    _is_bg = "bg" in _palette_name or "background" in _palette_name or "surface" in _palette_name
    if "warning" in _palette_name or "yellow" in _palette_name:
        PALETTE[_palette_key] = "#FFF3D6" if _is_bg else "#A86F12"
    elif "danger" in _palette_name or "error" in _palette_name or "red" in _palette_name:
        PALETTE[_palette_key] = "#FDEBED" if _is_bg else "#C2414B"
    elif "success" in _palette_name or "green" in _palette_name:
        PALETTE[_palette_key] = "#E6F5EF" if _is_bg else "#138365"
    elif "header" in _palette_name or "nav" in _palette_name or "banner" in _palette_name:
        PALETTE[_palette_key] = "#17324F"
    elif "border" in _palette_name or "divider" in _palette_name or "line" in _palette_name:
        PALETTE[_palette_key] = "#DFE7F1"
    elif "muted" in _palette_name or "subtle" in _palette_name or "secondary" in _palette_name:
        PALETTE[_palette_key] = "#718198"
    elif "panel" in _palette_name or "card" in _palette_name:
        PALETTE[_palette_key] = "#FFFFFF"
    elif "accent" in _palette_name or "primary" in _palette_name or "blue" in _palette_name:
        PALETTE[_palette_key] = "#2F6FED"
    elif _is_bg:
        PALETTE[_palette_key] = "#FFFFFF" if "surface" in _palette_name else "#F3F6FB"
    elif "text" in _palette_name or "foreground" in _palette_name or _palette_name.endswith("_fg"):
        PALETTE[_palette_key] = "#20334A"

def _apply_temu_visual_style(root):
    if getattr(root, "_temu_visual_style_applied", False):
        return
    try:
        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=("Segoe UI", 9), background="#F3F6FB", foreground="#20334A")
        style.configure("TFrame", background="#F3F6FB")
        style.configure("TLabel", background="#F3F6FB", foreground="#20334A",
                        font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(12, 8),
                        relief="flat", borderwidth=0, background="#E8EEF7",
                        foreground="#203A59")
        style.map("TButton",
                  background=[("pressed", "#D5E2F2"), ("active", "#DDE8F6"), ("disabled", "#EEF2F7")],
                  foreground=[("disabled", "#9AA7B7")])
        style.configure("Primary.TButton", background="#2F6FED", foreground="#FFFFFF",
                        padding=(14, 9), font=("Segoe UI", 9, "bold"))
        style.map("Primary.TButton",
                  background=[("pressed", "#1F55C5"), ("active", "#245FD7")],
                  foreground=[("disabled", "#DCE6F7")])
        style.configure("Secondary.TButton", background="#E8EEF7", foreground="#244361",
                        padding=(12, 8), font=("Segoe UI", 9, "bold"))
        style.map("Secondary.TButton", background=[("pressed", "#D5E2F2"), ("active", "#DDE8F6")])
        style.configure("TEntry", padding=(10, 8), fieldbackground="#FFFFFF",
                        foreground="#20334A", bordercolor="#D5DFEC", lightcolor="#D5DFEC",
                        darkcolor="#D5DFEC")
        style.map("TEntry", fieldbackground=[("focus", "#FFFFFF")],
                  bordercolor=[("focus", "#2F6FED")])
        style.configure("TCombobox", padding=(8, 6), fieldbackground="#FFFFFF",
                        foreground="#20334A", bordercolor="#D5DFEC")
        style.configure("TScrollbar", background="#DCE5F0", troughcolor="#F3F6FB",
                        borderwidth=0, arrowsize=12)
        root._temu_visual_style_applied = True
    except (tk.TclError, RuntimeError):
        root._temu_visual_style_applied = True
'''
    app_lines = app_source.splitlines(keepends=True)
    app_lines.insert(palette_line, theme_source)
    app_path.write_text("".join(app_lines), encoding="utf-8")

    version_info = ROOT / "TemuWMSApp" / "version_info_temu.txt"
    version_info.write_text("""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(2, 2, 0, 0), prodvers=(2, 2, 0, 0),
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Temu WMS'),
      StringStruct('FileDescription', 'Temu WMS Dashboard'),
      StringStruct('FileVersion', '2.2.0'),
      StringStruct('InternalName', 'TemuWMS'),
      StringStruct('OriginalFilename', 'TemuWMS.exe'),
      StringStruct('ProductName', 'Temu WMS Desktop'),
      StringStruct('ProductVersion', '2.2.0')
    ])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""", encoding="utf-8")

    print("Temu WMS build patch applied: rebrand, complete recognized-row fields, dynamic columns, search, CSV export.")


if __name__ == "__main__":
    main()
