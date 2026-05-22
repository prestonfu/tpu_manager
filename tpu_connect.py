#!/usr/bin/env python3
"""tpu-connect: SSH into a TPU VM via gcloud using stored metadata."""
import os
import subprocess
import sys
import yaml

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(THIS_DIR, 'data')


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description='SSH into a TPU VM via gcloud using stored project/zone metadata.'
    )
    parser.add_argument('tpu_name', help='TPU node name, e.g. v5e-tpu-128-0')
    parser.add_argument('--worker', type=int, default=0, help='Worker index (default: 0)')
    parser.add_argument('--root', action='store_true', help='SSH as root')
    parser.add_argument('--port', type=int, default=None, help='Forward port N: localhost:N -> remote:N')
    parser.add_argument('--dry', action='store_true', help='Print the command that would be run and exit')
    args = parser.parse_args()

    data_path = os.path.join(DATA_DIR, f'{args.tpu_name}.yaml')
    if not os.path.exists(data_path):
        print(f'No data file for {args.tpu_name!r}. Run: tpu-setup {args.tpu_name} <project>', file=sys.stderr)
        sys.exit(1)

    with open(data_path) as f:
        data = yaml.safe_load(f)

    project = data['project']
    zone = data['zone']

    user = 'root' if args.root else 'preston'
    ip = data['ips'][args.worker]

    port_flag = f'-L {args.port}:localhost:{args.port}' if args.port else ''

    direct_ssh = (
        f"ssh -t -o ConnectTimeout=5 -o StrictHostKeyChecking=no"
        f" -i ~/.ssh/google_compute_engine"
        f"{' ' + port_flag if port_flag else ''}"
        f" {user}@{ip}"
    )
    gcloud_cmd = (
        f"gcloud compute tpus tpu-vm ssh {user}@{args.tpu_name}"
        f" --project={project} --zone={zone} --worker={args.worker}"
        + (f" -- {port_flag}" if port_flag else "")
    )
    shell_cmd = f"{direct_ssh} || {gcloud_cmd}"

    if args.dry:
        print(shell_cmd)
        return

    os.execvp('bash', ['bash', '-c', shell_cmd])


if __name__ == '__main__':
    main()
