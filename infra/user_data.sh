#!/bin/bash
set -euxo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-buildx nginx certbot python3-certbot-nginx unzip
systemctl enable --now docker nginx
usermod -aG docker ubuntu

curl -fsSL https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o /tmp/awscli.zip
unzip -q /tmp/awscli.zip -d /tmp && /tmp/aws/install

install -d -o ubuntu -g ubuntu -m 750 /opt/finpulze /opt/finpulze/src
