# Changelog

This changelog shows the current release only.
Older releases are available as git tags on GitHub Releases.
## [0.3.2] - 2026-12-12

### Other

- Fix agy OAuth wait to allow manual challenge resolution (#42)

- Only capture localhost:51121 callbacks so a bare code= on
  the accounts.google.com consent redirect cannot overwrite it
- Continue polling past Google security challenges instead of
  aborting, giving the user time to resolve them manually
- Bail out with browser_closed if the browser closes mid-wait
