# Repository Guidelines

## Project Structure & Module Organization

This workspace currently contains no application source, tests, assets, or build configuration. No framework or language has been established. When introducing the application, keep its structure simple and document the chosen layout in `README.md`.

Suggested directories, once needed:

- `src/`: application source, grouped by feature or responsibility.
- `tests/`: automated tests, organized to match source modules.
- `public/` or `assets/`: static resources appropriate to the chosen framework.
- `docs/`: setup notes and architectural decisions.

Do not repurpose the existing environment-managed `.agents/`, `.aws/`, `.codex/`, or `.git/` directories for application files.

## Build, Test, and Development Commands

No build, test, lint, or local development commands are configured yet. When adding tooling, document exact installation and execution commands in `README.md` and provide reproducible dependency manifests and lockfiles where supported. Do not assume commands such as `npm test` exist until their scripts are defined.

## Coding Style & Naming Conventions

Follow the conventions of the language and framework selected for the project. Configure a formatter and linter early, including explicit indentation rules, and use them consistently. Prefer descriptive names and small modules with clear responsibilities. Keep filenames consistent within each module and avoid unrelated formatting changes.

## Testing Guidelines

No testing framework or coverage threshold currently exists. Add tests alongside new behavior and regression tests for bug fixes. Use descriptive test names that explain the expected behavior. Document the test runner, test file naming convention, and commands when the first suite is introduced.

## Commit & Pull Request Guidelines

Git history is unavailable in this workspace, so no existing commit convention can be verified. Use concise, imperative commit subjects, such as `Add reservation validation`.

Pull requests should explain the change, reference relevant issues, and describe validation performed. Include screenshots for visible interface changes. Identify configuration changes and any checks that could not be run.

## Security & Configuration

Never commit credentials, tokens, or private configuration. Use environment variables for secrets and provide sanitized configuration examples when needed.
