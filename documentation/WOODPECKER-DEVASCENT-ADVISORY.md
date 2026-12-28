# Advisory: DevAscent and Woodpecker (INF-CI-001)

**Status:** Design only. No DevAscent changes.  
**Date:** 2026-12-28

DevAscent stays on the current CI-off path: local work, commit, `deploy_to_standby`, qa-01 gate. Woodpecker does not replace that path.

If CI is later approved for DevAscent:

1. Keep GitHub Actions disabled. A Woodpecker webhook would be a separate decision.
2. Run untrusted pull-request jobs only on `ci-01`. Do not put deploy keys, MCP tokens, or STANDBY SSH on the worker.
3. Keep `deploy_to_standby` and `switch_traffic` on the existing MCP path. Woodpecker may report test results; it must not switch LIVE.
4. Reuse the qa-01 classified gate as the release authority. A Woodpecker green run is advisory until D-075/D-076 change.
5. Store no production database URL on the worker. Use a disposable database service in the pipeline.
6. Publish no DevAscent color host through `ci.cloudigan.net`.

Until that decision, leave `.woodpecker.yml` out of the DevAscent repo.
