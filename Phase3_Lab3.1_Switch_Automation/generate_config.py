#!/usr/bin/env python3
"""
Render an Arista EOS config from a YAML data model + Jinja2 template, and
optionally push it to a real (or cEOS) node over eAPI via Arista's own
pyeapi library — not hand-rolled JSON-RPC, since pyeapi is what real
network-automation teams actually use against eAPI.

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
        import pyeapi
    except ImportError:
        sys.exit(
            "pyeapi not found — pip3 install --user --break-system-packages pyeapi"
        )

    connection = pyeapi.client.connect(
        transport="https", host=host, username=user, password=password
    )
    node = pyeapi.client.Node(connection)
    # node.config() prepends "configure" / appends "end" itself — unlike the old
    # hand-rolled JSON-RPC version, we don't build that envelope by hand here.
    node.config(config_lines)
    print(f"pushed {len(config_lines)} config lines to {host} over eAPI (pyeapi)")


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
