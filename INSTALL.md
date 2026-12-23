# REIVAL — statistics upgrade

Install into the existing icebear740/icebear740 repository. Do NOT replace
your contribution-snake.yml, reival-banner.svg or other existing files.

1. Extract ZIP. Copy scripts/generate_stats.py, assets/stats-dark.svg,
   assets/stats-light.svg and .github/workflows/profile-stats.yml into the
   matching directories at the root of your local Git repository. Include
   the hidden .github folder. Do not upload the outer reival-stats-v2 folder.
2. Open the existing README.md. Remove the whole old GitHub Statistics
   section (third-party stats/streak images), stopping immediately before
   the Activity heading. Paste README-SNIPPET.md there.
3. Commit and push the changes to the default branch.
4. On GitHub Actions, choose Profile statistics, click Run workflow and
   select main (or your actual default branch).
5. When successful, the placeholder cards will be replaced with real statistics.
   If the workflow fails, inspect its log; the last good data is kept.

Example from Git Bash in the existing local repository (adjust extracted path):
```bash
git pull --ff-only
mkdir -p scripts assets .github/workflows
cp ../reival-stats-v2/scripts/generate_stats.py scripts/
cp ../reival-stats-v2/assets/stats-*.svg assets/
cp ../reival-stats-v2/.github/workflows/profile-stats.yml .github/workflows/
# Edit README.md with README-SNIPPET.md first
git add scripts/generate_stats.py assets/stats-dark.svg assets/stats-light.svg .github/workflows/profile-stats.yml README.md
git commit -m "feat: generate custom profile statistics"
git push
```

## Data definitions and limitations

- Contributions and streaks use the visible rolling-year public contribution
  calendar including anonymous private activity if enabled. Longest streak is
  for that rolling year, not all-time. Current streak allows a contribution-free
  current day until the day ends.
- Public owned repositories and stars use REST API. The language mix is code
  bytes from public owned non-fork repositories, excluding the profile repository.
- The graph HTML endpoint is not a stable documented API; if GitHub changes
  its format, the script fails rather than publishes misleading zeros.
- No PAT required. The built-in Actions token is used for public REST API calls
  and committing only these generated files, with anonymous public REST fallback.
- Every 6 hours (17 minutes past the hour, UTC), plus manual dispatch. Schedule,
  API caches and GitHub image caches may delay visible updates.
- The timestamp denotes last data change, not time of last check; unchanged
  figures will not create a new commit. The script leaves prior files on failures.
- Existing contribution snake workflow is unchanged; to align it to six-hour
  refreshes, optionally set its cron to '40 */6 * * *' (staggered).
- If branch rules prevent bot pushes, consult the repository policy. No need to
  disable unrelated security controls or grant access to company repositories.
