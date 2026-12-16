# Swiss Energy Explorer on poletto.org

Run these commands from `~/src/climate/ch-energy` on the Mac, with `system`
checked out alongside `climate`. The site uses its own styles. The importer
and its scheduled updates run on the personal VM.

## Routine releases

| Command | Result |
| --- | --- |
| `make build` | Copy the HTML, CSS and JavaScript to `build/ch-energy/`. |
| `make test` | Test data publication and cron setup with local fixtures. |
| `make preview` | Serve <http://127.0.0.1:8000/ch-energy/> with local data. Override `PORT` if needed. |
| `make deploy-staging` | Build and upload the three UI files to <https://stage.poletto.org/ch-energy/>. |
| `make deploy-status` | Show release hashes for staging, production and the previous production version. |
| `make deploy-prod` | Promote the verified staging release to <https://poletto.org/ch-energy/> and ensure the import schedule is installed. |
| `make rollback` | Swap the last two distinct production releases. Staging stays put. |
| `make prune-check` | List unreferenced releases on the server without removing them. |
| `make prune` | Run the same cleanup that follows staging and promotion. |

Successful staging uploads and promotions keep only the releases linked
by `staging`, `production` and `previous`. Rollback goes back one release.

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
   both Poletto vhosts.
2. Put the MapTiler browser key in `app/maptiler-key.txt` on the Mac. Allow
   `https://stage.poletto.org` and `https://poletto.org` as origins. If you
   have a backup of the geocoding cache, restore it to
   `app/data/geocode-cache.txt` to speed up the first import.
3. In `~/src/climate/ch-energy`, run these commands.

   ```sh
   make deploy-importer
   make seed-data
   make deploy-staging
   ```

   `make seed-data` uploads the browser key and, if available, the private
   cache. It preserves any existing VM cache and runs the first import on the
   VM. It refuses to replace an existing key or published data directory.
   If the import fails after the key is installed, fix the cause and retry
   with `make refresh-data`.
4. Open <https://stage.poletto.org/ch-energy/> with the preview login.
   Check that tiles, facility markers, both charts and the update date load.
5. Run `make deploy-prod`. After promotion, this installs a daily 06:24
   server-time import if no schedule exists. It preserves existing CH Energy
   schedules and logging. Skip `make setup-cron`, which schedules a standalone
   local import.
6. Verify <https://poletto.org/ch-energy/>, a saved `?s=` URL and the next
   scheduled update. The maxp.net redirects are managed by `maxpdotnet.yml`
   in `~/src/system/ansible`.

If cron setup fails, the UI has already been promoted. Check the import
user's crontab for unrecognized commands or conflicting log destinations.
Rerun `make deploy-prod` with the same staged release to retry.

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
