# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

KOPP is a wxPython desktop app for tracking working time, hour balances, annual leave and vacation. It uses Peewee/SQLite for storage, requires Python 3.14+, and is managed with uv.

## Commands

```bash
uv sync --group dev                                  # install, including pytest and ruff
uv run python kopp/createversion.py version.py       # generate kopp/version.py (gitignored)
uv run python -m kopp                                # run the app
uv run pytest                                        # all tests
uv run pytest test/test_database.py::test_database_migrates_legacy_records_without_piquet   # single test
uv run ruff check .                                  # lint
uv run python install/createapp.py OSX               # package with PyInstaller into bin/ (or Windows, Linux)
```

`kopp/version.py` must exist before the app can start: `framemain.py` and `frameabout.py` import it. It is not in a fresh clone.

## Architecture

**UI and logic are kept apart so logic can be tested without wx.** `frame*.py` modules hold the wx classes. Logic lives in wx-free modules (`database*.py`, `record_totals.py`, `timeconverter.py`, `durationparser.py`, `infodataimporter.py`, `xlsx_exporter.py`, `framemainlist_rows.py`), and the tests import only those. `framemainlist_rows.py` is the plain-Python data behind the wx `DataViewIndexListModel` in `framemainlist.py`. `ProjectDatabase.save_project` imports wx inside the function for the same reason.

**One global database binding.** The Peewee models bind to `database_proxy`, which each `Database(filename)` re-initializes. Queries such as `Records.select()` therefore always hit the most recently opened project, and only one can be active. Tests use a `Database(":memory:")` fixture.

**Project lifecycle.** A project is a `.kdb` SQLite file. A new project lives in `:memory:`; "Save as" copies it to a file through the SQLite backup API and then reopens that file. Once a file is open, edits are written to it immediately. `Database.__init__` creates tables and migrates old files.

**`FrameMain` is the coordinator.** It owns the `ProjectDatabase`, the record list and the docked info and graph panels (AUI panes). There is no change notification: after changing records, a handler must itself call `_reload_records_list()` (or update the list row), `_update_info_window()` and `_update_graph_window()`. `FrameRecord` is the add/edit dialog; it exchanges values through `FrameRecordData`, and `FrameMain._save_record_data` writes the record. Tags are the exception: the dialog creates those directly.

**Clipboard import.** `InfoDataImporter` parses balances copied from an external French-language system (labels such as `Solde HS`, values such as `112h10m` or `13,50j`, 8 hours per day). The result is only displayed in a support window (`framesupport.py`) and is not saved to the database.

## Conventions

- Durations are stored and computed as signed integer minutes. Use `TimeConverter` for hours/minutes; for negative totals it returns both parts negative.
- Record dates are naive datetimes at midnight, on purpose, to match the database and Excel exports.
- Column meanings in `records`: `hr_base` is hours done, `hr_maj` is the increased hours (majoration), `annual` is annualisation, `piquet` is on-call, `vac` is vacation. The HR figure shown to users is `hr_base + hr_maj`.
- Record values and dates can be NULL. Totals count undated records first, before any dated one.
- Adding a `records` column means updating the model, `Database._migrate_records_table` (it compares the exact ordered column list and rebuilds the table), both totals calculators, the list columns in `MainListViewData` and the XLSX exporter. The negative-value highlighting and the exporter's duration formatting use hard-coded column positions.
- Wrap UI strings in `_()` (gettext).
- HTML panels are Jinja2 templates in `kopp/templates/`, loaded with `load_html_template` from `frameinfo.py`, which also handles the PyInstaller bundle path. They render in `wx.html.HtmlWindow`, which supports only basic HTML.
- Toolbar icons are SVG strings in `bitmaps.py` with a `{}` placeholder for the light/dark colour.

## Versioning and CI

- The displayed version is `<major.minor>.<git commit count>`. To change major/minor, update `VERSION_MAJOR_MINOR` in `kopp/createversion.py`, the hard-coded `CFBundleShortVersionString` in `install/createapp.py`, and `pyproject.toml`.
- User-visible changes are recorded in `changelog.md` (Keep a Changelog format).
- Every push runs ruff and pytest on Linux only; the Windows and macOS workflows just build binaries, and attach them to published releases.
- `windows_deploy.yml` runs only on demand or on a published release: it compiles with Nuitka and builds an installer with Inno Setup (`install/kopp.iss`).
- The Linux workflow installs wxPython from `uv.lock` like any other dependency. Its PyPI Linux wheel is `manylinux_2_39`, so it needs glibc 2.39 or newer (Ubuntu 24.04); on older systems uv falls back to building from source.
