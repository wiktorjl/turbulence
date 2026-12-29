# Deployment

There are two ways to run the same image, `ghcr.io/wiktorjl/turbulence:latest`:

- **Podman and Tailscale Serve** (remi): private to the tailnet. Described first.
- **Docker Compose and Traefik** (soto): public. See
  [Docker Compose and Traefik](#docker-compose-and-traefik).

The web page runs on a server as two rootless Podman containers that share one
volume. Both use `ghcr.io/wiktorjl/turbulence:latest`.

| Unit | What it does |
|---|---|
| `turbulence.container` | Serves the page on `127.0.0.1:5000`. Always running. |
| `turbulence-refresh.container` | Downloads prices, recomputes the scores, exits. |
| `turbulence-refresh.timer` | Starts the refresh at 16:30 and 18:30 New York time, Monday to Friday. |

GitHub Actions (`.github/workflows/ci.yml`) tests every pull request. On each push
to `master` it also builds the image, checks that it starts, and publishes it as
`latest` and `sha-<commit>`.

## Install

Requires Podman 5 or later. If the package is private, log in once with a GitHub
token that has `read:packages`:

```bash
podman login --authfile ~/.config/containers/auth.json ghcr.io
```

From a checkout, or after copying `deploy/` to the server:

```bash
mkdir -p ~/.config/containers/systemd ~/.config/systemd/user
cp deploy/*.container ~/.config/containers/systemd/
cp deploy/*.timer ~/.config/systemd/user/
loginctl enable-linger "$USER"
systemctl --user daemon-reload
systemctl --user start turbulence.service
systemctl --user start turbulence-refresh.service   # first data, takes a minute or two
systemctl --user enable --now turbulence-refresh.timer
curl http://127.0.0.1:5000/healthz
```

Then make it reachable on your tailnet:

```bash
tailscale serve --bg --https=443 --set-path=/turbulence http://127.0.0.1:5000
```

The page works under any path prefix without extra settings.

## Updates

`podman auto-update` replaces the running container when a new `latest` is
published, and goes back to the previous image if the new one fails its health
check. Turn on its timer if the server does not already use it:

```bash
systemctl --user enable --now podman-auto-update.timer
```

To stay on one version, set `Image=` to a `sha-<commit>` tag in both
`.container` files, then run `systemctl --user daemon-reload` and restart
`turbulence.service`.

## Troubleshooting

```bash
systemctl --user status turbulence.service turbulence-refresh.timer
journalctl --user -u turbulence-refresh.service -n 50
systemctl --user start turbulence-refresh.service   # refresh now
```

If updates stop arriving, the page says that its reading is out of date.

## Remove

```bash
tailscale serve --https=443 --set-path=/turbulence off
systemctl --user disable --now turbulence-refresh.timer
systemctl --user stop turbulence.service
rm ~/.config/containers/systemd/turbulence*.container ~/.config/systemd/user/turbulence-refresh.timer
systemctl --user daemon-reload
podman volume rm turbulence-data
```

## Docker Compose and Traefik

`deploy/compose.yaml` runs the page and the refresh as two containers behind a
Traefik that is already running, at `https://soto.wiktor.io/turbulence`. To use
another host name, change the router rule in the file.

```bash
mkdir -p ~/turbulence
cp deploy/compose.yaml ~/turbulence/   # or scp it; no checkout is needed
cd ~/turbulence
docker compose up -d                   # first data takes a minute or two
docker compose ps
```

The `refresh` container stays running. It refreshes at startup and then on the
same schedule as the Podman timer.

Updates are manual:

```bash
docker compose pull && docker compose up -d
```

To stay on one version, put `TURBULENCE_TAG=sha-<commit>` in `~/turbulence/.env`
and run `docker compose up -d`.

```bash
docker compose logs --tail 50 refresh   # troubleshoot
docker compose restart refresh          # refresh now
docker compose down                     # remove; add -v to delete the data too
```
