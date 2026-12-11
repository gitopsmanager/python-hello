# Copyright (c) 2026 GitOps Manager, S.L.
# SPDX-License-Identifier: Apache-2.0
#
# The current Ubuntu LTS and its own python3; the app needs nothing else.
FROM ubuntu:26.04

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY server.py bg.jpg ./

# Not root. The number, not a name, so Kubernetes can check runAsNonRoot.
USER 10001:10001

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["python3", "server.py"]
