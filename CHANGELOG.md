# Changelog

This changelog shows the current release only.
Older releases are available as git tags on GitHub Releases.
## [0.3.3] - 2026-12-28

### Fixed

- *(ci)* Remove unsupported uv-version input from setup-uv in release workflow (#46)

### Other

- Fix brave profile guard to report false when no lock or socket exists (#48)

Return true on unexpected socket state errors so stale detection doesn't mask a running instance
