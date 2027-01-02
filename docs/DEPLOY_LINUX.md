# Linux VM guide (written, not yet run on a real server; nothing is deployed for you)

    sudo useradd --system --create-home --home-dir /var/lib/aether aether
    sudo python3 -m venv /opt/aether/venv
    sudo /opt/aether/venv/bin/pip install "aether-research[integrations]==0.3.0"   # after you publish 0.2.0
    sudo -u aether /opt/aether/venv/bin/aether --home /var/lib/aether init
    sudo -u aether /opt/aether/venv/bin/aether --home /var/lib/aether verify-live
    sudo cp deploy/*.service /etc/systemd/system/ && sudo systemctl daemon-reload
    sudo systemctl enable --now aether-engine aether-api

No Tkinter or VibeUI is needed on the server. Secrets (for example `ADS_API_TOKEN=...`) go in
`/etc/aether/aether.env`, mode 0600, never in Git. Any config key can be set as `AETHER_<KEY>`.

## Reaching it from your computer (recommended: SSH tunnel, nothing exposed)
    ssh -N -L 8765:127.0.0.1:8765 you@server
    # copy /var/lib/aether/data/api.token to a private local file, then:
    aether dashboard --url http://127.0.0.1:8765 --token-file aether.token

The dashboard's Start button launches an engine from the API process. Under systemd manage the engine with
`systemctl` (pause and resume work from the dashboard).

## Direct TLS (only if you must)
`serve --host 0.0.0.0 --certfile cert.pem --keyfile key.pem --allowed-host your.name` with
`AETHER_ALLOW_REMOTE=1`, plus a firewall allowing only your address. One shared token, no user accounts and no
rate limiting beyond a 0.5 s delay on bad tokens: do not treat it as a hardened public service.

## Backups and recovery
Daily verified SQLite backups in `data/backups` (7 kept). Copy them and `data/raw` off the machine.
To restore: stop both services and replace `data/aether.db` (remove `-wal` and `-shm`).
