# Publish reports to GitHub Pages

The interactive HTML report is the primary testing output. Store the original
report and run configuration under `projects/<deck>/results/<run-id>/`.
Stage only public files under `docs/reports/<deck>/<run-id>/`. GitHub's file
browser displays HTML source, so share the rendered Pages URL when deployed.

## One-time setup

In **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**.
The [Pages workflow](../.github/workflows/publish-reports.yml) requires Pages
and deployment permissions. Its deployment is restricted to `main`.

## Every new test report

1. Check the full report locally, including its sortable table, card inspector
   and linked files. Keep raw game logs, credentials and private data out of
   `docs/reports/`.
2. Stage the report with the [publishing helper](../.github/scripts/report_site.py).
   List only files intended for public access, including every local file
   linked by the HTML. The destination must be new.

   ```sh
   deck=aragorn
   run=2026-12-27-b4-adaptive-02
   src="projects/$deck/results/$run/report"
   dst="docs/reports/$deck/$run"
   python3 .github/scripts/report_site.py stage --source "$src" --dest "$dst" \
     --files report.html cards.csv sources.csv composition.csv summary.json \
       run.json selection.json blocks.json analysis.md
   ```

   Adjust the source and file list to the actual report. The helper rejects
   missing local links and does not copy unlisted files. For an existing
   report, update its public files deliberately and rerun the build check.
3. Commit the original results and staged public files on the working branch.
   The Pages workflow deploys on a push to `main` affecting reports or the
   workflow. A feature-branch commit alone does not publish a Pages site.
   After merging to `main`, or if needed, use **Actions → Publish reports to
   GitHub Pages → Run workflow** with `main` selected.
4. After pushing the report to `main`, make a small empty push to retrigger
   publication if the Pages site would otherwise return 404. From a clean
   working tree on `main`, run `git commit --allow-empty -m "Refresh GitHub Pages"`
   followed by `git push origin main`. The workflow has path filters, so an
   empty commit alone may not start it. If no new run appears, manually run
   **Publish reports to GitHub Pages** on `main` via Actions.
5. Check the Actions run. The deployment job verifies the deployed site
   fingerprint, index and report links. Open the report and check its table,
   inspector and downloads. Share the verified Pages URL in the chat and
   result summary. If deployment is pending or blocked, say so and provide
   the source link as a fallback.

The standard URL is
`https://schmidmerlin.github.io/MTG-Decktester/reports/<deck>/<run-id>/report.html`.
Use the deployment URL for a custom domain. The site index is at the Pages root.

## Local build check

```sh
python3 .github/scripts/report_site.py build --site /tmp/mtg-report-site
```

The build lists missing local links in Actions warnings for historical reports.
New reports should pass the stricter staging check before publication. This
local check does not deploy or verify the live site.
