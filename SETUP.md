# Setup

One-time steps for the repo owner. After this, the repo updates itself.

1. **Create the repo and push.** Create a public repository on GitHub and push this code to its `main` branch. Scheduled workflows only run from the default branch.

2. **Use your own URLs.** If your repo is not `devii69493/India_AQI`, replace that text in `README.md` (badges and raw URLs).

3. **Allow the workflow to write.** In the repo, open Settings > Actions > General > Workflow permissions, choose "Read and write permissions", and save. No secrets or tokens are needed; the workflow uses the built-in `GITHUB_TOKEN`.

4. **Run the backfill** on your computer so the history does not start empty:

   ```bash
   pip install -r requirements.txt
   python scripts/backfill.py
   python scripts/update_readme.py
   git add data README.md
   git commit -m "data: backfill"
   git push
   ```

   This repo already includes a 30-day backfill, so you can skip this step unless you changed `cities.json`.

5. **Trigger the first run by hand.** Open the Actions tab, pick "Daily update", and click "Run workflow". A green run that says "No changes to commit" is normal if the data is already up to date.

After that the workflow runs every day at 01:17 UTC (06:47 India time).

## Useful commands

```bash
python scripts/fetch.py                    # fetch yesterday
python scripts/fetch.py --date 2026-11-25  # fetch or repair one day
python scripts/backfill.py --days 60       # a longer history
python -m unittest discover tests          # run the tests
```
