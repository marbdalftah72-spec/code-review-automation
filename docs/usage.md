# Usage

See the README quick start. Presets: default, strict, lenient, security.
Config JSON keys mirror `ReviewConfig` fields; generate one with the
`init` command. Use `--diff changes.patch` to only report findings on
changed lines, and `--db reviews.db` to persist history. Exit code 1
means a finding at or above `fail_on` severity exists (CI gate).
