#!/usr/bin/env python3
"""
Render an Arista EOS config from a YAML data model + Jinja2 template, and
optionally push it to a real (or cEOS) node over eAPI.

Render only:
  python3 generate_config.py data/leaf1.yml

Render + push over eAPI (node must already have eAPI enabled — see README):
  python3 generate_config.py data/leaf1.yml --push --host 172.20.20.5 \
      --user admin --password admin
"""

import argparse
import pathlib
import sys

try:
    import yaml
except ImportError:
    sys.exit("pyyaml not found — pip3 install --user --break-system-packages pyyaml")

try:
    from jinja2 import Environment, FileSystemLoader
except ImportError:
    sys.exit("jinja2 not found — pip3 install --user --break-system-packages jinja2")

HERE = pathlib.Path(__file__).parent


def render(data_path):
    data = yaml.safe_load(pathlib.Path(data_path).read_text())
    env = Environment(
        loader=FileSystemLoader(HERE / "templates"),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template("config.j2")
    rendered = template.render(**data)
    return data["hostname"], rendered


def push_eapi(host, user, password, config_lines):
    try:
        import requests
    except ImportError:
        sys.exit(
            "requests not found — pip3 install --user --break-system-packages requests"
        )

    url = f"https://{host}/command-api"
    payload = {
        "jsonrpc": "2.0",
        "method": "runCmds",
        "params": {
            "version": 1,
            "cmds": ["enable", "configure"] + config_lines + ["end"],
            "format": "json",
        },
        "id": "generate_config.py",
    }
    resp = requests.post(
        url, json=payload, auth=(user, password), verify=False, timeout=10
    )
    resp.raise_for_status()
    result = resp.json()
    if "error" in result:
        sys.exit(f"eAPI error: {result['error']}")
    print(f"pushed {len(config_lines)} config lines to {host} over eAPI")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_file", help="e.g. data/leaf1.yml")
    ap.add_argument(
        "--push", action="store_true", help="push over eAPI instead of just rendering"
    )
    ap.add_argument("--host", help="mgmt IP/hostname for eAPI push")
    ap.add_argument("--user", default="admin")
    ap.add_argument("--password", default="admin")
    args = ap.parse_args()

    hostname, rendered = render(args.data_file)

    out_path = HERE / "generated" / f"{hostname}.cfg"
    out_path.write_text(rendered)
    print(f"rendered -> {out_path}")

    if args.push:
        if not args.host:
            sys.exit("--push requires --host")
        # skip blank lines and comment-only "!" lines — eAPI wants real config commands
        lines = [
            line
            for line in rendered.splitlines()
            if line.strip() and line.strip() != "!"
        ]
        push_eapi(args.host, args.user, args.password, lines)


if __name__ == "__main__":
    main()
