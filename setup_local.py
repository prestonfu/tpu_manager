#!/usr/bin/env python3
"""tpu-setup-local: fetch TPU external IPs via gcloud and update ~/.ssh/config."""
import os
import re
import subprocess
import sys
import yaml

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(THIS_DIR, 'data')

# Hardcoded zone — change if your TPUs live elsewhere
ZONE = 'europe-west4-b'

SSH_CONFIG = os.path.expanduser('~/.ssh/config')
SSH_KEY = '~/.ssh/google_compute_engine'
SSH_USER = 'preston'


def describe_tpu(tpu_name, project, zone):
    cmd = [
        'gcloud', 'compute', 'tpus', 'tpu-vm', 'describe', tpu_name,
        f'--zone={zone}',
        f'--project={project}',
        '--format=yaml',
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f'gcloud error:\n{result.stderr}', file=sys.stderr)
        sys.exit(1)
    return yaml.safe_load(result.stdout)


def extract_external_ips(tpu_data):
    ips = []
    for endpoint in tpu_data.get('networkEndpoints', []):
        ip = endpoint.get('accessConfig', {}).get('externalIp')
        if ip:
            ips.append(ip)
    return ips


def write_data_file(path, ips, project, zone):
    with open(path, 'w') as f:
        yaml.dump({'project': project, 'zone': zone, 'ips': ips}, f, default_flow_style=False)


# ---------------------------------------------------------------------------
# SSH config helpers
# ---------------------------------------------------------------------------

def read_ssh_config():
    if not os.path.exists(SSH_CONFIG):
        return ''
    with open(SSH_CONFIG) as f:
        return f.read()


def write_ssh_config(text):
    with open(SSH_CONFIG, 'w') as f:
        f.write(text)


def build_ssh_block(hostname, ip, user):
    return (
        f'Host {hostname}\n'
        f'  User {user}\n'
        f'  HostName {ip}\n'
        f'  IdentityFile {SSH_KEY}\n'
        f'  StrictHostKeyChecking no\n'
    )


def find_host_block(config_text, hostname):
    pattern = re.compile(
        r'^(Host[ \t]+' + re.escape(hostname) + r'[ \t]*\n(?:[ \t]+.*\n)*)',
        re.MULTILINE,
    )
    m = pattern.search(config_text)
    if m:
        return m.start(), m.end()
    return None


def prompt_yes(question):
    answer = input(question + ' [y/N] ').strip().lower()
    return answer == 'y'


def update_ssh_config(hostname, first_ip, user):
    config_text = read_ssh_config()
    span = find_host_block(config_text, hostname)
    new_block = build_ssh_block(hostname, first_ip, user)

    if span is not None:
        old_block = config_text[span[0]:span[1]]
        if old_block == new_block:
            print(f'SSH config: Host {hostname} already up-to-date.')
            return
        print(f'\nExisting SSH config block for {hostname}:\n{old_block}')
        print(f'Will be replaced with:\n{new_block}')
        if not prompt_yes(f'Update Host {hostname} in ~/.ssh/config?'):
            print('Skipped SSH config update.')
            return
        config_text = config_text[:span[0]] + new_block + config_text[span[1]:]
    else:
        config_text = config_text.rstrip('\n') + '\n\n' + new_block
        print(f'SSH config: adding Host {hostname}.')

    write_ssh_config(config_text)
    print(f'SSH config updated for Host {hostname} -> {first_ip}')


def clear_known_hosts(ips):
    for ip in ips:
        result = subprocess.run(
            ['ssh-keygen', '-f', os.path.expanduser('~/.ssh/known_hosts'), '-R', ip],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            print(f'Cleared known_hosts entry for {ip}')


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    import argparse
    parser = argparse.ArgumentParser(
        description='Fetch TPU external IPs from gcloud and update IP file + SSH config.'
    )
    parser.add_argument('tpu_name', help='TPU node name, e.g. v5e-tpu-32-0')
    parser.add_argument('project', help='GCP project ID, e.g. cmu-aidm-v2')
    parser.add_argument('--zone', default=ZONE, help=f'GCP zone (default: {ZONE})')
    parser.add_argument('--user', default=SSH_USER, help=f'SSH user (default: {SSH_USER})')
    parser.add_argument('--ssh-hostname', default=None,
                        help='Hostname alias in ~/.ssh/config (default: same as tpu_name)')
    args = parser.parse_args()

    ssh_hostname = args.ssh_hostname or args.tpu_name

    print(f'Describing TPU {args.tpu_name} in project {args.project} zone {args.zone}...')
    tpu_data = describe_tpu(args.tpu_name, args.project, args.zone)

    ips = extract_external_ips(tpu_data)
    if not ips:
        print('No external IPs found in TPU description.', file=sys.stderr)
        sys.exit(1)

    print(f'Found {len(ips)} external IP(s): {" ".join(ips)}')
    clear_known_hosts(ips)

    os.makedirs(DATA_DIR, exist_ok=True)
    data_path = os.path.join(DATA_DIR, f'{args.tpu_name}.yaml')
    write_data_file(data_path, ips, args.project, args.zone)
    print(f'Wrote data to {data_path}')

    update_ssh_config(ssh_hostname, ips[0], args.user)


if __name__ == '__main__':
    main()
