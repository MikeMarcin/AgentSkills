# Run the board service on a NAS

One container for the service and one for its own Tailscale node. The service listens on
loopback inside that node's network, so nothing on the home network or the internet can
reach it. It holds no repository key.

Creating the node's key, changing access rules and running anything with `sudo` are the
owner's steps. The commands below use `nas` for the host and `/srv/shadow-board` for the
folder. Use your own.

## 1. Allow the node (owner, in the Tailscale admin console)

Under Access controls, add a tag for the node:

```json
"tagOwners": {"tag:shadow-board": ["autogroup:owner"]}
```

If an existing rule already lets your own devices reach everything, add nothing else.
Otherwise allow them this one port:

```json
"grants": [{"src": ["autogroup:owner"], "dst": ["tag:shadow-board"], "ip": ["tcp:443"]}]
```

Merge these into the existing sections. Do not use `autogroup:member` here: it includes every
person in the tailnet. A machine that has a tag of its own needs its own rule. Do not give the node the
`funnel` attribute. MagicDNS and HTTPS certificates must be on.

Then create an auth key under Settings, Keys: **not** reusable, **not** ephemeral, tagged
`tag:shadow-board`, and pre-approved if your tailnet approves devices.

## 2. Send the files and the machine list

Every machine makes its own token and sends only its hash. `race.py prepare` does that for
the machines in the race and writes `machines.json`. For a real project, each machine runs
`board_shadow.py token` instead.

```sh
ssh nas 'mkdir -m 700 /srv/shadow-board /srv/shadow-board/requests'
git archive HEAD:services/board | ssh nas 'tar -xf - -C /srv/shadow-board'
ssh nas 'cat > /srv/shadow-board/machines.json' < machines.json
```

## 3. Start it (owner)

```sh
ssh -t nas 'sudo python3 /srv/shadow-board/deploy/nas.py setup /srv/shadow-board/machines.json'
```

It lists what it will register, builds the image on the NAS, asks for the auth key without
showing it, and logs in. Then it removes the key from its settings and from the containers,
and checks that no port is published, Funnel is off and a backup exists. It ends with the
service's address. Running it again is safe: it updates the image and adds new machines, but
never replaces a token.

`nas.py status` repeats the checks. If the TUN device is missing after a NAS restart, `setup`
offers to load it.

### The status page

`https://shadow-board.example.ts.net/status` shows progress towards the proof, open items, who
is working on what and the latest operations. It has the same access rule as the service, and
it only reads. Its settings file is private, because it names projects:

```json
{"window": {"start": "2027-01-01T18:00:00Z", "days": 3, "operations": 200, "machines": 3, "answered_percent": 99},
 "projects": ["my-project"],
 "other": [{"name": "Races between machines", "done": true, "note": "Passed Jan 1"}]}
```

```sh
ssh -t nas 'sudo python3 /srv/shadow-board/deploy/nas.py dashboard /srv/shadow-board/dashboard.json'
```

This makes a token for the page on the NAS, builds the page as a separate container and adds
`/status` to the running node. The service and the node are not restarted. Run it again after
changing the settings, the page or the registered machines. The numbers count operations since
`start`, without failed commands and those still waiting for a report, so they can be lower than
in `board_shadow.py report`.

If the service stops answering, the page says so and keeps the last numbers it had. It cannot
tell you when the whole NAS is off: use `board_git.py status` then.

## 4. Race the machines

The race settings file is private, because it names machines:

```json
{"url": "https://shadow-board.example.ts.net", "git_port": 19418, "rebuild_port": 18090,
 "drill": {"ssh": ["ssh", "nas"], "folder": "/srv/shadow-board/requests"},
 "machines": [
  {"name": "laptop", "agent": ["python3", "-B", "services/board/race/agent.py", "--folder", "/tmp/race"]},
  {"name": "desk", "tunnel": "desk", "agent": ["ssh", "desk", "python3 -B board/services/board/race/agent.py --folder race"]}]}
```

`tunnel` is the SSH name of another machine. Through it, that machine reaches a synthetic
Git remote which only this machine's loopback serves. Each machine needs a copy of
`services/board` and `skills/spec-toolkit-core`, Git and Python 3.11 or newer.

The race restarts the service and restores it from a backup. That needs Docker, so the owner
leaves this running in a terminal. It accepts six fixed requests and nothing else, ends when
the race does, and refuses to restore anything once a real project is registered:

```sh
ssh -t nas 'sudo python3 /srv/shadow-board/deploy/nas.py drill /srv/shadow-board/requests'
```

```sh
python3 services/board/race/race.py race.json run --folder RESULTS
```

| Step | What must hold |
|---|---|
| `access` | Unknown and revoked tokens are refused. A token for one project cannot see another |
| `claims` | Two sessions on every machine claim one card at the same moment. One wins, every round |
| `reservations` | No number is offered twice while any offer is open |
| `lost_replies` | A machine that hung up before the answer asks again and learns the same answer |
| `vanished` | A machine dies holding a card. Nobody else gets it, and it can come back |
| `stale` | An owner who gave the card back cannot finish it |
| `restarts` | The service is killed under load. Still one winner every round |
| `commands` | The real `claim` runs in every clone at once. Git accepts all of them, and the service catches each duplicate |
| `restored` | After going back to an older backup, it answers nothing until the machines have caught it up |
| `rebuilds` | The second machine rebuilds the service from Git and receipts, first from `board-state`, then from the checkpoint on `main` |

Leave out `drill` and add `service_port` and a `service` agent to rehearse the same steps
against a service on this machine.

## 5. Probe from outside

From a device that is not on the tailnet, both of these must fail:

```sh
curl -m 5 https://shadow-board.example.ts.net/healthz
curl -m 5 http://NAS-LAN-ADDRESS:8080/healthz
```

## Backups

The service makes one verified copy a day in the `backups` volume and keeps 14. A failure is
written to the container log and tried again every 10 minutes. `nas.py status` names the
latest copy.

To go back to one, run `nas.py restore-backup NAME`, then `board_client.py ... recover` on
every machine, then `nas.py admin finish-restore PROJECT`. Until then the service refuses
ordinary requests, so an old copy cannot give out a card that was claimed since. The database
it replaced stays beside it. If operations are still missing, rebuild from Git as described
in the [service README](../README.md#rebuild-a-lost-service).

A token revoked after the backup was made works again, so revoke it once more:
`nas.py admin revoke NAME`.
