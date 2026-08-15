# Topology — Switch Automation

Not a network topology in the L2/L3 sense — this lab's "topology" is the data pipeline itself, so it's documented as a flow rather than a node diagram.

```mermaid
flowchart LR
    A["data/leaf1.yml<br/>(hostname, interfaces, BGP, ACLs)"] -->|Jinja2 render| B["templates/config.j2"]
    B --> C["generated/leaf1.cfg<br/>(rendered EOS config)"]
    C -->|eAPI push<br/>runCmds over HTTPS| D["live cEOS node<br/>(eAPI enabled)"]
```

- **`data/*.yml`** is the only thing that changes per device — one file per switch
- **`templates/config.j2`** stays fixed across every device it's applied to
- **`generated/*.cfg`** is committed so config changes show up as a normal git diff, independent of whether a device was actually pushed to
- **eAPI push** is optional (`--push` flag) — render-only is the safe default, since the whole point is to review the diff before it ever touches a device

Push target for this lab is whichever cEOS node has `management api http-commands` enabled — see `README.md` for the exact commands.
