# Swiss Energy Explorer on poletto.org

Run these commands from `~/src/climate/ch-energy` on the Mac, with `system`
checked out alongside `climate`. The site uses its own styles. The importer
and its scheduled updates run on the personal VM.

## Routine releases

| Command | Result |
| --- | --- |
| `make build` | Copy the HTML, CSS and JavaScript to `build/ch-energy/`. |
| `make test` | Check data publication and failed imports with local fixtures. |
| `make preview` | Serve <http://127.0.0.1:8000/ch-energy/> with local data. Override `PORT` if needed. |
| `make deploy-staging` | Build and upload the three UI files to <https://stage.poletto.org/ch-energy/>. |
| `make deploy-status` | Show release hashes for staging, production and the previous production version. |
| `make deploy-prod` | Verify and promote the current staging release to <https://poletto.org/ch-energy/>. |
| `make rollback` | Swap the last two distinct production releases. Staging stays put. |

Test the map, production and trade tabs and a saved URL before promotion.
Staging and production read the same published data. A UI rollback leaves
data and the browser key alone. Keep data changes compatible with both UIs.

Local preview needs Python 3, a browser key at `app/maptiler-key.txt`
and the three compressed datasets plus `last-update.txt` in `app/data/`.
Run `make import` with Docker available if the data is missing. Preview
uses a temporary directory and never uploads your local data or key.
The two example datasets alone are incomplete.

## First rollout

1. From `~/src/system/ansible`, run `make personal-check`, review the diff
   and run `make personal`. This creates `/var/www/ch-energy` and configures
   both Poletto vhosts. The original maxp.net service keeps running.
2. Check the MapTiler browser key's allowed origins for
   `https://stage.poletto.org` and `https://poletto.org`. Keep the existing
   origin during the transition. The browser fetches this key directly.
3. In `~/src/climate/ch-energy`, run the following between scheduled imports.

   ```sh
   make deploy-importer
   make seed-data
   make deploy-staging
   ```

   The seed copies the current VM's key, geocoding cache, three compressed
   datasets and update date from `/var/www/maxp/html/ch-energy/`. It leaves
   the old installation intact and refuses to replace an existing setup.
   The new importer uses the separate Docker tag `ch-energy-importer:poletto` so
   the old cron jobs can continue to use their existing image.
4. Open <https://stage.poletto.org/ch-energy/> with the preview login.
   Check that tiles, facility markers, both charts and the update date load.
   Run `make refresh-data` to test the new importer and check staging again.
5. Run `make deploy-prod`. Verify <https://poletto.org/ch-energy/> and a
   saved `?s=` URL there. From `~/src/system/ansible`, review
   `make maxpdotnet-check` and apply `make maxpdotnet`. Check the old
   bookmark and the redirect before publishing the updated maxp.net homepage.
6. On the VM, edit the existing import user's crontab with `crontab -e`.
   Keep each job's schedule and logging. Replace its old working directory
   and `make import` command with the following command.

   ```sh
   cd /var/www/ch-energy/importer && make update-shared
   ```

   Check `crontab -l` for duplicates and verify the next scheduled update.
   The old `setup-cron` helper adds a separate weekly local import and
   should be skipped here.

## Data maintenance

Run `make deploy-importer` after changes to the Dockerfile, dependencies,
Makefile or importer scripts. Use `make refresh-data` for an immediate VM
import. Avoid overlapping a scheduled run. Neither command promotes a UI.

Under `/var/www/ch-energy/`, the `importer/` directory holds the import
tools and private working data, including `app/data/geocode-cache.txt`.
Back up that cache and `shared/maptiler-key.txt`. Apache serves only that
browser key, the published files in `shared/data/` and the selected UI.
The importer validates the complete set before replacing individual public
files and writes the update date last. Both plain and gzipped JSON are
available at the usual `data/*.json` URLs.
