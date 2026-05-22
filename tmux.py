#!/usr/bin/env python3
import os
import shlex
import time
import libtmux
import yaml
from tqdm import tqdm


this_dir = os.path.dirname(os.path.abspath(__file__))


def load_tpu_data(tpu_name):
    data_path = os.path.join(this_dir, 'data', f'{tpu_name}.yaml')
    if not os.path.exists(data_path):
        raise FileNotFoundError(f'No data file for {tpu_name!r}. Run: tpu-setup {tpu_name} <project>')
    with open(data_path) as f:
        return yaml.safe_load(f)


def update_local_tmux_for_tpu(tpu_name, tag, ips, project, zone, root=False):
    """
    Create/refresh a local tmux session named `{tpu_name}_{tag}`, one pane per worker.
    Each pane SSHes to the worker IP and attaches to remote tmux session `tag`.
    """
    server = libtmux.Server()
    session_name = f'{tpu_name}_{tag}'

    session = next((s for s in server.list_sessions() if s.name == session_name), None)
    if session is not None:
        server.kill_session(session_name)
    session = server.new_session(session_name=session_name, attach=False, window_name='w0')
    window = session.active_window
    window.select()

    user = 'root' if root else 'preston'
    # Remote command run after connecting (either via SSH or gcloud fallback)
    attach_cmd = (
        "bash -lc 'tmux has-session -t {tag} 2>/dev/null && exec tmux attach -t {tag} "
        "|| {{ echo \"[worker {i}] attach failed; existing sessions:\"; tmux ls; sleep 86400; }}'"
    )
    gcloud_cmd = (
        "gcloud compute tpus tpu-vm ssh {user}@{tpu_name}"
        " --project={project} --zone={zone} --worker={i}"
        " -- {attach}"
    )

    for i, ip in tqdm(enumerate(ips), total=len(ips)):
        if i == 0:
            pane = window.active_pane
        elif i == 1:
            window = session.new_window(attach=False)
            window.select()
            pane = window.active_pane
        else:
            window.select()
            window.split()
            time.sleep(0.05)
            pane = window.panes[-1]

        pane.select()

        attach = attach_cmd.format(tag=shlex.quote(tag), i=i)
        fallback = gcloud_cmd.format(
            user=user, tpu_name=tpu_name, project=project, zone=zone, i=i,
            attach=shlex.quote(attach),
        )
        direct_ssh = (
            f"ssh -t -o ConnectTimeout=5 -o StrictHostKeyChecking=no"
            f" -i ~/.ssh/google_compute_engine {user}@{ip} {shlex.quote(attach)}"
        )
        shell_cmd = f"{direct_ssh} || {fallback}"
        pane.send_keys(shell_cmd, enter=True)
        window.select_layout('tiled')

    print(f'View the results with: tmux attach -t {session_name}')


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('tpu_name', type=str)
    parser.add_argument('tag', type=str)
    parser.add_argument('--root', action='store_true', help='SSH as root')

    args = parser.parse_args()

    data = load_tpu_data(args.tpu_name)

    update_local_tmux_for_tpu(
        tpu_name=args.tpu_name,
        tag=args.tag,
        ips=data['ips'],
        project=data['project'],
        zone=data['zone'],
        root=args.root,
    )


if __name__ == '__main__':
    main()
