# config-collector

Collects VPN configs from public text files on GitHub, removes duplicates,
drops invalid entries, sorts the rest by server country, and publishes one
text file per country in `output/`. Runs entirely on GitHub Actions.

## How it works

| Step | Script | Input | Output |
|------|--------|-------|--------|
| 1. Load + dedupe | `src/loader.py` | `sources.txt` | `cache/merged.txt` |
| 2. Validate | `src/validator.py` | `cache/merged.txt` | `cache/valid.txt` |
| 3. Classify | `src/geo.py` | `cache/valid.txt` | `output/<Country>.txt`, `output/all-config.txt`, `output/_summary.txt` |
| 4. Publish | `.github/workflows/collect.yml` | `output/` | commit to this repo |

Supported protocols: vmess, vless, trojan, ss, hysteria2 (hy2), hysteria, tuic.

## Add or change sources

Edit `sources.txt`: one raw-file URL per line, up to 30. Lines starting with `#`
are ignored. Plain-text and base64 subscriptions both work.

## Use the results

Each country file is a ready subscription link, named with the full English
country name (spaces become underscores), for example:

```
https://raw.githubusercontent.com/akhiAki/config-collector/main/output/Germany.txt
https://raw.githubusercontent.com/akhiAki/config-collector/main/output/United_States.txt
```

`output/all-config.txt` holds a copy of every config from all the country files,
in one file:

```
https://raw.githubusercontent.com/akhiAki/config-collector/main/output/all-config.txt
```

`output/_summary.txt` lists how many configs each country and city has.
`output/Unknown.txt` holds configs whose location is unknown.

## Run it

- **On GitHub:** Actions tab, "Collect configs", "Run workflow". It also runs
  every 6 hours once the workflow is on the default branch.
- **On your computer:**
  ```
  pip install -r requirements.txt
  python src/loader.py && python src/validator.py && python src/geo.py
  ```

## Repo layout

```
sources.txt            subscription URLs
requirements.txt       Python dependencies
src/                   loader.py, validator.py, geo.py
output/                generated country files (committed by the workflow)
cache/                 temporary files and the GeoIP database (not committed)
.github/workflows/     collect.yml
```

## Notes and limits

- Validation checks the **format** only. It does not test whether a server is online.
- The country is where the **server address** is located (DB-IP Lite database).
  Servers behind a CDN can exit elsewhere.
- Branches: `develop-cloud` for new work, then `develop`, then `main`.

## Troubleshooting

- *"sources.txt has no URLs yet"*: add your links to `sources.txt`.
- *Commit step fails with permission denied*: set Settings, Actions, General,
  Workflow permissions to "Read and write permissions".
- *"Could not download the DB-IP database"*: the download URL or network failed;
  re-run, and if it repeats, check the URL pattern in `src/geo.py`.
