# config-collector

Collects VPN configs from public text files on GitHub, removes duplicates, drops
dead servers, sorts the rest by server country, and publishes the result on the
`data` branch. Runs entirely on GitHub Actions, once a day.

## How it works

| Step | Script | Output |
|------|--------|--------|
| 1. Load + dedupe | `src/loader.py` | `cache/merged.txt`, `cache/by_source.json` |
| 2. Validate | `src/validator.py` | `cache/valid.txt` |
| 3. Smart dedupe + liveness | `src/check.py` | `cache/checked.txt` |
| 4. Locate + export | `src/geo.py`, `src/export.py` | `output/` |
| 5. Publish | `.github/workflows/collect.yml` | `data` branch |

Supported protocols: vmess, vless, trojan, ss, hysteria2 (hy2), hysteria, tuic.

## Where the results are

The results live on the **`data` branch**, not on `main`. Its history is replaced on
every run, so the repository does not grow. Subscription links look like this:

```
https://raw.githubusercontent.com/akhiAki/config-collector/data/all-config.txt
https://raw.githubusercontent.com/akhiAki/config-collector/data/countries/Germany.txt
```

```
all-config.txt           every config in one file
Cloudflare.txt           servers behind Cloudflare (real location unknown)
CDN.txt                  servers behind other CDNs (Fastly, Akamai, ...)
README.md                statistics, changes since the last run, sources report
countries/Germany.txt    one file per country (full English name, _ for spaces)
countries/Others.txt     countries with fewer than 20 configs, together
protocols/vless.txt      one file per protocol
limited/all-config.txt   at most 1000 configs, spread across countries
_state/                  small files remembered between runs
```

Every config is renamed to `<flag> Country - City - Number`. CDN ones are named
`Cloudflare - Number` or `CDN - Number`.

## Add or change sources

Edit `sources.txt`: one raw-file URL per line, up to 30. Lines starting with `#` are
ignored. Plain-text and base64 subscriptions both work. The sources report in the
`data` branch README shows which sources are worth keeping and flags sources that
failed or added nothing new for 5 runs in a row ("consider removing").

## Failure memory

A server that was open before is kept until it fails 3 runs in a row, so one blocked
or flaky run does not remove it. A server that has never been seen open and fails is
dropped at once. Change `MAX_FAILS` in `src/check.py` to adjust this.

## Run it

- **On GitHub:** Actions tab, "Collect configs", "Run workflow". Scheduled runs
  happen daily at 03:00 UTC.
- **On your computer:**
  ```
  pip install -r requirements.txt
  python src/loader.py && python src/validator.py && python src/check.py && python src/geo.py
  ```
- **Tests:** `python -m unittest discover -s tests -v` (also run automatically).

## Notes and limits

- The country is where the **server address** is (DB-IP Lite database). Servers behind
  a CDN are separated because their real location is unknown.
- The liveness test makes one short TCP connection per unique server. An open port does
  not prove the proxy works, and servers that block GitHub's IP ranges may look dead.
  UDP-based protocols (hysteria, hysteria2, tuic) are kept untested. Set
  `SKIP_LIVENESS: "1"` in the workflow to turn the test off.
- Smart dedupe treats configs with the same server, port, credentials and settings as
  duplicates even if their names differ.
- Public configs can be read or modified by whoever runs the server. Do not use them
  for anything sensitive.

## Troubleshooting

- *"sources.txt has no URLs yet"*: add your links to `sources.txt`.
- *Publish step fails with 403*: set Settings, Actions, General, Workflow permissions
  to "Read and write permissions".
- *"Could not download the DB-IP city database"*: re-run; if it repeats, check the URL
  pattern in `src/geo.py`. A missing ASN database is not fatal.
