# KOPP

![KOPP icon](art/kopp_icon.png)

KOPP is a desktop application for tracking working time, hour balances, annual leave, vacation time, and related comments.

The application is written in Python, uses wxPython for the graphical interface, Peewee with SQLite for local data storage, and PyInstaller for distributable builds.

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/) for dependency and virtual environment management
- Git, used by the version generation script

The main runtime dependencies are declared in `pyproject.toml`:

- `wxPython`
- `peewee`
- `jinja2`
- `pyinstaller`

Development dependencies are in the `dev` dependency group:

- `pytest`
- `ruff`

## Installation

Install the project dependencies with uv:

```bash
uv sync
```

For development, include the dev dependency group:

```bash
uv sync --group dev
```

## Version File

KOPP generates `kopp/version.py` from the current Git state. The generated file contains the commit id, commit count, branch name, and application version prefix.

Generate it manually with:

```bash
uv run python kopp/createversion.py version.py
```

The packaging script also regenerates this file before building.

## Running the Application

Start KOPP from the project root:

```bash
uv run python -m kopp
```


## Tests and Linting

Run the unit tests:

```bash
uv run pytest
```

Run Ruff:

```bash
uv run ruff check .
```

## Building Binaries

Application binaries are created with `install/createapp.py`, which wraps PyInstaller.

Supported platform arguments are:

- `Windows`
- `Linux`
- `OSX`

Examples:

```bash
uv run python install/createapp.py Windows
uv run python install/createapp.py OSX
uv run python install/createapp.py Linux
```

Build outputs are written under `bin/`. The generated executable or application bundle name includes the Git commit count, for example `kopp_31`.

## Continuous Integration

The project uses four GitHub Actions workflows:

- Linux: runs on every push, installs development dependencies, runs Ruff, and runs the unit tests.
- Windows: runs on every push and on published GitHub releases, builds the application, uploads the workflow artifact, and attaches the zip file to the release.
- windows_deploy: runs only on demand (Actions tab, "Run workflow") and on published GitHub releases, compiles the application with Nuitka, builds an installer with Inno Setup (`install/kopp.iss`), and attaches `kopp-windows-setup_<commit count>.exe` to the release. The Nuitka cache is saved by on-demand runs on `main` and reused by later runs, including releases.
- macOS: runs on every push and on published GitHub releases, builds the application, uploads the workflow artifact, and attaches the zip file to the release.

The Windows, windows_deploy and macOS workflows intentionally do not run unit tests; they focus on binary packaging.

## Project Layout

```text
kopp/                 Application source code
kopp/templates/       HTML templates used by the application
test/                 Unit tests
install/createapp.py  PyInstaller build helper
install/kopp.iss      Inno Setup script for the Windows installer
art/                  Application icons and artwork
.github/workflows/    GitHub Actions workflows
```

## Generated and Local Files

The following paths are generated locally and should not be committed:

- `.venv/`
- `bin/`
- `kopp/version.py`
- Python cache files

See `.gitignore` for the full list.
