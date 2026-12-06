# config-collector

Collects VPN configs from public text files on GitHub, removes duplicates,
drops invalid entries, sorts the rest by server country, and publishes one
text file per country in `output/`. Runs entirely on GitHub Actions.

## How it works

| Step | Script | Input | Output |
|------|--------|-------|--------|
| 1. Load + dedupe | `src/loader.py` | `sources.txt` | `cache/merged.txt` |
| 2. Validate | `src/validator.py` | `cache/merged.txt` | `cache/valid.txt` |
| 3. Smart dedupe + liveness | `src/check.py` | `cache/valid.txt` | `cache/checked.txt` |
| 4. Classify + export | `src/geo.py`, `src/export.py` | `cache/valid.txt` | the `output/` folder (see below) |
| 5. Publish | `.github/workflows/collect.yml` | `output/` | commit to this repo |

Supported protocols: vmess, vless, trojan, ss, hysteria2 (hy2), hysteria, tuic.

## Add or change sources

Edit `sources.txt`: one raw-file URL per line, up to 30. Lines starting with `#`
are ignored. Plain-text and base64 subscriptions both work.

## Output folder

```
output/
  all-config.txt           every config, in one file
  Cloudflare.txt           servers behind Cloudflare (real location unknown)
  README.md                statistics and a report on each source
  countries/Germany.txt    one file per country (full English name, _ for spaces)
  countries/Others.txt     countries with fewer than 20 configs, together
  protocols/vless.txt      one file per protocol
  limited/all-config.txt   at most 1000 configs, spread across countries
```

Every config is renamed to `Country - City - Number` (Cloudflare ones to
`Cloudflare - Number`). Subscription link pattern:

```
https://raw.githubusercontent.com/akhiAki/config-collector/main/output/countries/Germany.txt
https://raw.githubusercontent.com/akhiAki/config-collector/main/output/all-config.txt
```

## Run it

- **On GitHub:** Actions tab, "Collect configs", "Run workflow". It also runs
  once a day (03:00 UTC) once the workflow is on the default branch.
- **On your computer:**
  ```
  pip install -r requirements.txt
  python src/loader.py && python src/validator.py && python src/geo.py
  ```

## Repo layout

```
sources.txt            subscription URLs
requirements.txt       Python dependencies
src/                   loader.py, validator.py, check.py, geo.py, export.py
output/                generated country files (committed by the workflow)
cache/                 temporary files and the GeoIP database (not committed)
.github/workflows/     collect.yml
```

## Notes and limits

- Validation checks the **format**. Then each unique TCP server gets one short
  connection test (3 s). UDP-based protocols (hysteria, hysteria2, tuic) are kept
  untested. An open port does not prove the proxy works, and servers that block
  GitHub's IP ranges may look dead. Set `SKIP_LIVENESS: "1"` in the workflow to
  turn the test off.
- Smart dedupe treats configs with the same server, port, credentials and settings
  as duplicates even if their names differ.
- The country is where the **server address** is located (DB-IP Lite database).
  Servers behind a CDN can exit elsewhere.
- Servers behind Cloudflare are listed separately, not in country files.

## Troubleshooting

- *"sources.txt has no URLs yet"*: add your links to `sources.txt`.
- *Commit step fails with permission denied*: set Settings, Actions, General,
  Workflow permissions to "Read and write permissions".
- *"Could not download the DB-IP database"*: the download URL or network failed;
  re-run, and if it repeats, check the URL pattern in `src/geo.py`.
