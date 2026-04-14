# tpu-manager

Utilities for managing TPU VMs.

## Install

```bash
pip install -e .
```

## Commands

### `tpu-setup <tpu_name> <project>`

Fetches external IPs from gcloud, writes `data/{tpu_name}.yaml` (with `ips`, `project`, `zone`),
clears stale `known_hosts` entries, and adds/updates the host in `~/.ssh/config`.

```bash
tpu-setup v5e-tpu-32-0 cmu-aidm-v2
tpu-setup v5e-tpu-32-0 cmu-aidm-v2 --zone us-central2-b
```

### `tpu-tmux <tpu_name> <tag>`

Opens a local tmux session with one pane per worker, each connecting via
`gcloud alpha compute tpus tpu-vm ssh` and attaching to a remote tmux session by tag.

```bash
tpu-tmux v5e-tpu-32-0 train
tpu-tmux v5e-tpu-32-0 train --root
```

### `gcloud-connect <tpu_name>`

SSH into a single worker via gcloud using stored project/zone metadata.

```bash
gcloud-connect v5e-tpu-128-0
gcloud-connect v5e-tpu-128-0 --worker 3
gcloud-connect v5e-tpu-128-0 --root
```
