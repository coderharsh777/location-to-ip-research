# Optional Nmap and SpiderFoot integrations

## Status and scope

Nmap and SpiderFoot are optional tools, separate from the geographic discovery
engine. The dashboard and geographic discovery continue to work if either tool
is missing. No production database, DB-IP CSV, or `.venv-web` dependency has
been changed for this integration.

On the inspected Windows 11 x64 system:

- Nmap 7.993 is installed at
  `C:\Program Files (x86)\Nmap\nmap.exe`. It is not on `PATH`; its executable
  reports an i686 build and Npcap 1.90.
- Npcap 1.90 is installed and its service is running. It was not reinstalled.
- SpiderFoot v4.0.0 is checked out at `D:\Tools\spiderfoot` and its separate
  Python 3.11.9 environment is `D:\Tools\spiderfoot-venv`.
- SpiderFoot reports GPLv2 in its v4.0 README. Review its license before
  redistribution or creating a combined/derivative distribution.

Both integrations are disabled unless explicitly enabled in the local server
environment, and neither starts work during application startup or a status
check. Nmap runs only after a user submits its dashboard form with a single
allowlisted IP and an authorization attestation. SpiderFoot runs only after a
user submits its form, selects one reviewed module, and passes its exact
allowlisted IP or domain. The SpiderFoot server is not started by this
application. No Nmap scan or SpiderFoot investigation was run while
implementing or testing these integrations.

## Installation record and repeatable commands

The approved source checkout is the official `v4.0` tag at commit
`b9c345de5b085debc7444fc10e0e26e7745df5f2`. Its declared dependency install
initially failed because its legacy PyYAML build did not work under the
available Python 3.11 build-isolation toolchain. Installing Cython 0.29.37 and
Wheel in the separate environment, then using `--no-build-isolation`, allowed
the declared requirements to install. No project requirements file was
changed.

For a fresh, empty `D:\Tools` destination, the setup sequence used was:

```powershell
New-Item -ItemType Directory -Force -Path D:\Tools | Out-Null
git clone --branch v4.0 --depth 1 https://github.com/smicallef/spiderfoot.git D:\Tools\spiderfoot
py -3.11 -m venv D:\Tools\spiderfoot-venv
& D:\Tools\spiderfoot-venv\Scripts\python.exe -m pip install 'Cython<3' wheel
& D:\Tools\spiderfoot-venv\Scripts\python.exe -m pip install --no-build-isolation -r D:\Tools\spiderfoot\requirements.txt
```

The setup was verified without a scan or investigation:

```powershell
& 'C:\Program Files (x86)\Nmap\nmap.exe' --version
& 'D:\Tools\spiderfoot-venv\Scripts\python.exe' 'D:\Tools\spiderfoot\sf.py' --version
& 'D:\Tools\spiderfoot-venv\Scripts\python.exe' -m pip check
```

The verified SpiderFoot output was `SpiderFoot 4.0.0`, and `pip check`
reported no broken requirements. The Nmap output identified Nmap 7.993 and
Npcap 1.90. These checks do not establish that every SpiderFoot module works
with Python 3.11, nor do they validate any external collection operation.

Nmap and Npcap were already installed, so no installer was downloaded. If a
future repair or upgrade is approved, use only the official
[Nmap download page](https://nmap.org/download.html) and
[Npcap download page](https://npcap.com/#download). Nmap changes under Program
Files or PATH and Npcap driver/service installation require administrator
approval/UAC. Do not reinstall Npcap unless it is required and the current
installation is confirmed unusable.

## Adapter configuration

The Nmap adapter accepts an explicit executable path or the
`NMAP_EXECUTABLE` environment variable. If neither is set, it checks the
installed path `C:\Program Files (x86)\Nmap\nmap.exe` before checking `PATH`.
The backend integration is enabled only when `NMAP_ENABLED=1` and
`NMAP_ALLOWED_TARGETS` contains exact individual IP addresses. For example:

```powershell
$env:NMAP_ENABLED = '1'
$env:NMAP_EXECUTABLE = 'C:\Program Files (x86)\Nmap\nmap.exe'
$env:NMAP_ALLOWED_TARGETS = '127.0.0.1'
```

The dashboard submits one IP at a time. CIDR ranges, wildcards, hostnames, and
arbitrary ranges are rejected; loopback is accepted only when that exact
address is explicitly allowlisted. The operator must also enter a scope
description and check an authorization confirmation for every scan. These are
user attestations, not independent proof of permission.

The backend calls Python `subprocess.run` with `shell=False` and a fixed
argument list. The profile is:

```text
nmap.exe -n -sT -sV --version-light --top-ports 20 -T2 --max-retries 1
  --host-timeout 120s --open -oX - <single IP>
```

The command captures Nmap XML from stdout and parses host, address, open-port,
service, product, and version fields. It does not enable NSE scripts, OS
detection, UDP scans, or traceroute. Nmap's host-discovery probes and light
service-version probes are still network activity and require the per-scan
user confirmation. The scan has a 130-second process timeout. Only the
user-entered target is scanned; DB-IP ranges and Pakistan-wide ranges are
never inputs to this integration. See the official
[Nmap reference](https://nmap.org/book/man.html) and
[version-detection documentation](https://nmap.org/book/man-version-detection.html).

### SpiderFoot 4.0.0 interface and module review

The installed checkout is the official `v4.0` tag at commit
`b9c345de5b085debc7444fc10e0e26e7745df5f2`, and its `VERSION` file reports
4.0.0. The official v4.0 README documents the local web UI/CLI and recommends
starting the server with `sf.py -l 127.0.0.1:5001`. The official `sfcli.py`
implementation uses these local web UI interfaces:

- `GET /ping` and `GET /modules` to check the service and exact module IDs.
- `POST /startscan` with `scanname`, `scantarget`, `modulelist`, `typelist`,
  and `usecase`; this integration sends its explicit selected module ID and
  leaves `typelist` and `usecase` empty.
- `GET /scanstatus?id=...` and `GET /scaneventresults?id=...` for status and
  results.

These are the version-specific open-source interfaces used by SpiderFoot's
own CLI, not an invented endpoint or a claim that the open-source edition
provides SpiderFoot HX's REST API. SpiderFoot's `startscan` implementation
automatically adds its required `sfp__stor_db` result-storage module; no
additional collection module is selected by the application. The local
SpiderFoot server must be started separately and bound to loopback. The app
does not launch it.

Configuration is opt-in and target-specific:

```powershell
$env:SPIDERFOOT_ENABLED = '1'
$env:SPIDERFOOT_HOME = 'D:\Tools\spiderfoot'
$env:SPIDERFOOT_URL = 'http://127.0.0.1:5001'
$env:SPIDERFOOT_ALLOWED_TARGETS = 'example.com,127.0.0.1'
```

Only a local HTTP loopback server URL is accepted. A user must provide one IP
or domain, select exactly one compatible reviewed module, describe scope, and
confirm authorization. The dashboard status check reads local configuration
only; the service is contacted only after the user submits an investigation.
The open-source server stores results in its own SpiderFoot database through
its required storage module; it does not write to the project's geographic
SQLite database.

The installed module sources were reviewed rather than trusting their
`Passive` classification:

- `sfp_ripe` is offered for an IP target. Its source queries RIPEstat network
  and WHOIS APIs for the selected address/prefix and can return related
  registry-prefix data. It does not probe target ports, but it does disclose
  the target to RIPE and is not a physical-location source.
- `sfp_whois` is offered for a domain target. Its source queries the public
  WHOIS service for the domain; it does not connect to target services.
- `sfp_dnsraw` is excluded because its event handler queries DNS record types
  and can continue querying discovered related names. `sfp_dnsresolve` is
  excluded because it resolves aliases and can iterate addresses within
  discovered netblocks. `sfp_sslcert` makes direct TLS connections to target
  services. `sfp_ipinfo` queries an external provider for physical-location
  data and requires an API key.

The selected modules can still contact external services and disclose the
target. A `Passive` label is not a safety guarantee. SpiderFoot status and
findings are displayed without making physical-location claims.

No credentials or API keys are stored in the repository. If future approved
passive modules require keys, supply them through a local secret manager or
environment configuration and review each module's outbound behavior first.

## Normalized evidence

`NormalizedEvidence` records:

- `evidence_id`, `source_tool`, and `target`
- `evidence_type`, `observed_value`, `observed_at`, and optional `confidence`
- optional `authorization_scope` and `collection_status`

`normalize_evidence` canonicalizes timestamps to UTC and structured observation
values to deterministic JSON. Source/evidence pairs stay distinct:

- DB-IP: `geographic_association` (approximate dataset association only)
- Nmap: `observed_services`
- SpiderFoot: `registration_information`, `routing_information`, or
  `osint_finding`

Registration and routing records are not geographic proof. DB-IP coordinates
do not establish the physical location of an IP endpoint, device, subscriber,
or individual. Observed services are time-bound observations, not proof of
ownership or authorization.

## Tests

Run the project regression checks from the project root:

```powershell
& '.venv-web\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_*.py'
& '.venv-web\Scripts\python.exe' -B -m unittest discover -s tests\web -p 'test_*.py'
node --test tests\web\test_map_view.cjs tests\web\test_csv_export.cjs
```

The new integration tests mock `subprocess.run` and SpiderFoot's local HTTP
client. Tests do not execute Nmap, start SpiderFoot, launch investigations, or
make network requests.
