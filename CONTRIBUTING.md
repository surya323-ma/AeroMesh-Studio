# Contributing
1. Fork, create a branch, `make install`.
2. `make dev` runs the app on http://localhost:5000 (the built-in demo works without a video).
3. Run `make lint test` before opening a PR.
Pipeline stages live in `pipeline/` and run as scripts inside a job work directory, so keep them path-relative (`reconstruction/...`).
