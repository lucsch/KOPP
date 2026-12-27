# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [v1.4.92] - 2026-12-27 

### Added 

- Adding a calculator dialog (Ctrl+K) adding up durations typed or pasted one per line, also available when editing a record (#9, #12)
- Adding toolbar buttons for the import window (#10) and the calculator (#11)
- Adding a Windows installer, compiled with Nuitka (#13)

### Changed

- Updating libraries, including wxPython 4.4.0 and peewee 4.5.5

### Fixed

- On macOS, the Enter key is no longer intercepted by the "Edit..." menu when typing in other windows

## [v1.3.72] - 2026-08-07

### Added

- Adding a new support window for importing the clipboard (#8)

### Changed

- Adding colors in the info window to match the graph window (#7)

## [v1.2.61] - 2026-08-03

### Added

- Adding a new field for "Piquet" (#6)
- Added an icon in the title bar (#4)

### Fixed

- Some minor UI issues linked to the borders

### Changed

- Changing the +100% to +25% (#5) 

## [v1.1.53] - 2026-07-23

### Added

- Adding a window for displaying the data graphicaly (#3)
- Adding an option to export the data to a xslx file (#1)
- Adding a toolbar and a search control (#2)

### Fixed 

- When deploying on OSX, export only the .app directory

## [v1.0.38] - 2026-07-12

First release
