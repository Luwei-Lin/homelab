# Phase 3 · Lab 3.1 — Automating Switch Provisioning

`Python` `Infrastructure as Code` `YAML`

**Objective:** automate support tasks to reduce error rates and manual workload — generate and push standard Arista configs (interfaces, BGP, ACLs) to a blank cEOS node via eAPI, from a YAML data model, instead of hand-typing CLI.

See [`topology.md`](topology.md) for the pipeline diagram — this lab's "topology" is a data flow, not a network, so it's a Mermaid flowchart rather than a node graph.

## How it fits together

```
data/leaf1.yml  --(Jinja2)-->  templates/config.j2  --render-->  generated/leaf1.cfg  --eAPI-->  live device
```

The data model (`data/*.yml`) is the only thing that changes per-device — the template stays fixed, which is the actual point of infrastructure-as-code here: config drift becomes a diff in a YAML file, not a diff in hand-typed CLI history.

## Setup

```bash
pip3 install --user --break-system-packages pyyaml jinja2 pyeapi
```

Push uses [`pyeapi`](https://github.com/arista-eosplus/pyeapi) — Arista's own Python client for eAPI, not hand-rolled JSON-RPC. This is the same library real network-automation teams reach for; it's what Ansible's `arista.eos` collection and most in-house Arista tooling build on.

To push over eAPI, the target cEOS node needs eAPI enabled first — it isn't on by default even in the lab configs used elsewhere in this repo, so add this to whatever node you're pushing to:
```
management api http-commands
   no shutdown
```
Then find its container's IP (`docker inspect <container> | grep IPAddress`, or `sudo clab inspect -t <topo>.yml`) — that's the `--host` value.

## Execution

**Render only** (safe, no device needed — check the output before ever pushing):
```bash
python3 generate_config.py data/leaf1.yml
cat generated/leaf1.cfg
```

**Push to a live node:**
```bash
python3 generate_config.py data/leaf1.yml --push --host <container-ip> --user admin --password admin
```

**Verify it landed:**
```bash
docker exec <container-name> Cli -c "show running-config section bgp"
```

## Deliverables

- `generate_config.py` — the Python source
- `templates/config.j2` — the Jinja2 template (interfaces, BGP, ACLs)
- `data/*.yml` — one data model per device; add more devices by copying `leaf1.yml`, not by touching the template
- `generated/*.cfg` — rendered output, committed so you can diff config changes across data-model edits without needing a live device

## Notes

- `pyeapi.client.connect()` talks HTTPS with basic auth by default and doesn't verify the device's self-signed cert — fine for a lab, never do that against anything real without pinning the cert or using a proper CA
- `node.config(lines)` handles entering/exiting config mode itself — no manual `["enable", "configure", ...lines, "end"]` envelope needed, unlike raw JSON-RPC
- The template intentionally has no error handling for malformed YAML — this is a lab tool, not production automation; the honest failure mode is "it throws a KeyError and tells you exactly which field is missing," which is more useful here than a swallowed exception
