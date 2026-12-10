<!--
SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>

SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Reproducible build

Goal: anyone can build the app image from this repository and get **bit for bit the same image** as the one CI built,
so that nobody has to trust the build machine.

## What is fixed

| Input | How it is fixed |
| --- | --- |
| Base image | `mcr.microsoft.com/playwright/python:v1.65.3-noble` pinned by its digest in `fooodie/Dockerfile` |
| Ubuntu packages (Tesseract, Poppler) | amd64: installed from the Ubuntu archive snapshot `UBUNTU_SNAPSHOT` (`snapshot.ubuntu.com`, build argument with a fixed default) – the same package versions on every build |
| Python packages | `fooodie/requirements.txt` with exact versions and SHA-256 hashes (`pip install --require-hashes`) |
| App files | the commit itself |
| Timestamps | `SOURCE_DATE_EPOCH` = time of the last commit. BuildKit uses it for the image configuration and, with `rewrite-timestamp=true`, for every file in the layers; pip writes hash-checked `.pyc` files instead of time-stamped ones |
| Build traces | apt and dpkg logs, apt caches, the ldconfig cache and debconf/dpkg backup files are removed in the same step |

## How it is checked

The workflow [`reproducible.yml`](../.github/workflows/reproducible.yml) runs on every change to `fooodie/` and on
`main`: it builds the amd64 image **twice from scratch** (two separate builders, `--no-cache --pull`) and compares the
two image digests. It fails if they differ and lists the layers that differ.

Build it yourself and compare (Docker with Buildx):

```sh
export SOURCE_DATE_EPOCH="$(git log -1 --format=%ct)"
docker buildx build --no-cache --platform linux/amd64 --build-arg SOURCE_DATE_EPOCH \
  --output type=oci,dest=fooodie.tar,rewrite-timestamp=true fooodie
tar -xOf fooodie.tar index.json        # the digest in "manifests" is the image digest
```

Two builds of the same commit give the same digest.

## Limits (honestly)

- **aarch64:** Canonical's snapshot service does not serve `ubuntu-ports` (it answers 401). On arm64 the Ubuntu packages
  therefore come from the normal Ubuntu 24.04 sources and can change with Ubuntu security updates between two builds. The
  base image, the Python packages and the app itself are fixed there as well; only the Tesseract/Poppler packages and their
  libraries are not frozen.
- **Published images on ghcr.io:** they are built by `home-assistant/builder`, which adds the label
  `org.opencontainers.image.created` with the build time and compresses with zstd. Their file contents come from the same
  inputs and `SOURCE_DATE_EPOCH` is passed in, but the builder does not export with `rewrite-timestamp=true`: files written
  during the build (installed packages, app files) can keep their build-time timestamps in the published layers. The
  published image digest therefore differs from the reproducible build because of that label, the compression and these
  file timestamps. What `reproducible.yml` proves is that the **Dockerfile** builds reproducibly.
- The snapshot date is moved forward deliberately (a commit changing `UBUNTU_SNAPSHOT`) to pick up security updates of the
  Ubuntu packages.
