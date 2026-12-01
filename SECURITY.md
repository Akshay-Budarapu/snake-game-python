# Security & Privacy Policy

## Security and Privacy Design
- **Offline-Only Execution**: Snake Game makes zero network connections and collects no telemetry.
- **Safe Local Persistence**: `HighScoreStore` writes only `{schema_version, high_score}` atomically (`high_score.json.tmp -> high_score.json`) to the OS user data directory, rejects negative/boolean/non-integer/oversized values, and backs up corrupted files to `.bak`.
- **Non-Fatal Audio**: Audio synthesis and mixer initialization failures are caught gracefully so gameplay continues silently without crashing.

## Reporting a Vulnerability
1. Do not post public exploit details in a public issue.
2. Report the issue privately to the maintainer (**Akshay Budarapu**, GitHub: `Akshay-Budarapu`, https://github.com/Akshay-Budarapu).
