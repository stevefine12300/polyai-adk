## Project Rules

- Before making any change to files within a PolyAI Agent Studio project (anything under `steven-ws/`), always read and reference `rules.md` in the repo root first. Follow the resource formats, best practices, and CLI workflow described there.

- don't ask for approval to fetch content if it is non-risky. Always request to push to Github.

- The `poly` CLI is installed in the project venv at `/Users/stevenfine/projects/polyai-adk/.venv`. To run CLI commands, either activate it first (`source /Users/stevenfine/projects/polyai-adk/.venv/bin/activate`) or call the binary directly (`/Users/stevenfine/projects/polyai-adk/.venv/bin/poly ...`). `POLY_ADK_KEY` is already exported in the user's shell profile, so no re-auth is needed. Installation docs: https://polyai.github.io/adk/get-started/installation/ — do not re-install.

- Builder knowledge base (curated rules, patterns, and templates for building PolyAI agents) is cloned to `/Users/stevenfine/projects/builder-knowledge` (repo: `PolyAI-LDN/builder-knowledge`). Consult it before designing or implementing agent resources — especially `rules/`, `quick-reference/`, `design/`, and `project-template/`. Run `git -C /Users/stevenfine/projects/builder-knowledge pull` to refresh.
