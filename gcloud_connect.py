#!/usr/bin/env python3
"""gcloud-connect: SSH into a TPU VM via gcloud using stored metadata."""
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
    args = parser.parse_args()

    data_path = os.path.join(DATA_DIR, f'{args.tpu_name}.yaml')
    if not os.path.exists(data_path):
        print(f'No data file for {args.tpu_name!r}. Run: tpu-setup {args.tpu_name} <project>', file=sys.stderr)
        sys.exit(1)

    with open(data_path) as f:
        data = yaml.safe_load(f)

    project = data['project']
    zone = data['zone']

    cmd = [
        'gcloud', 'alpha', 'compute', 'tpus', 'tpu-vm', 'ssh', args.tpu_name,
        f'--project={project}',
        f'--zone={zone}',
        f'--worker={args.worker}',
    ]
    if args.root:
        cmd += ['--ssh-flag=-l root']

    os.execvp(cmd[0], cmd)


if __name__ == '__main__':
    main()
