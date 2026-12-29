# Temu WMS Dashboard source

This folder contains the build-time customization applied to the verified Conso Dashboard WMS reader.

The build workflow:
1. Restores and checksum-verifies the original Conso source archive.
2. Rebrands the desktop app as Temu WMS.
3. Extends captured WMS records with additional fields from the actual JSON/DOM row, filtering likely secrets from display.
4. Adds dynamic columns, in-table search, sortable headings and CSV export.
5. Compiles/tests the Python modules and publishes a self-contained Windows x64 executable.

The application continues using the official corporate login through Microsoft Edge and only reads the configured WMS host. It does not store passwords, cookies or access tokens. See `README_TemuWMS_RU.md` in the repository root for end-user instructions and limitations.
