#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu droplet for this stack. Run as root; safe to run again.
#
#     curl -fsSL https://raw.githubusercontent.com/<owner>/llms/main/portfolio/deploy/bootstrap.sh -o bootstrap.sh
#     less bootstrap.sh && sudo bash bootstrap.sh
#
# Does: swap, firewall, automatic security updates, a `deploy` user that can run docker, and
# /srv/llms owned by it. Does NOT: touch sshd_config (a typo there locks you out of the box),
# clone the repo (needs a deploy key you create), or write .env (holds secrets).
# Assumes Docker and git are already installed, as they are on this droplet.
set -euo pipefail

DEPLOY_USER=deploy
REPO_DIR=/srv/llms
SWAP_SIZE=4G

[[ $EUID -eq 0 ]] || { echo "run as root (sudo bash $0)" >&2; exit 1; }
command -v docker >/dev/null || { echo "docker is not installed" >&2; exit 1; }
docker compose version >/dev/null || { echo "the docker compose plugin is not installed" >&2; exit 1; }

echo "== packages"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ufw unattended-upgrades curl >/dev/null
dpkg-reconfigure -f noninteractive unattended-upgrades

echo "== swap"
# 8 GB is enough for the stack at rest, but Docling ingestion in api, worker and streamlit can
# spike together. Without swap the kernel OOM-kills a container mid-ingest instead of slowing down.
if swapon --show --noheadings | grep -q .; then
  echo "swap already on: $(swapon --show --noheadings | awk '{print $1, $3}')"
else
  fallocate -l "$SWAP_SIZE" /swapfile
  chmod 600 /swapfile
  mkswap /swapfile >/dev/null
  swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
  sysctl -q -w vm.swappiness=10
  echo 'vm.swappiness=10' > /etc/sysctl.d/99-swappiness.conf
  echo "swap on: $SWAP_SIZE"
fi

echo "== firewall"
# This covers host services (sshd). It does NOT cover published Docker ports -- Docker's rules run
# before ufw's -- which is why every service except nginx binds 127.0.0.1 in the compose files.
ufw allow OpenSSH >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
ufw --force enable >/dev/null
ufw status | sed -n '1,12p'

echo "== deploy user"
if ! id "$DEPLOY_USER" >/dev/null 2>&1; then
  adduser --disabled-password --gecos "" "$DEPLOY_USER" >/dev/null
fi
usermod -aG docker "$DEPLOY_USER"
if [[ -f /root/.ssh/authorized_keys && ! -f /home/$DEPLOY_USER/.ssh/authorized_keys ]]; then
  install -d -m 700 -o "$DEPLOY_USER" -g "$DEPLOY_USER" "/home/$DEPLOY_USER/.ssh"
  install -m 600 -o "$DEPLOY_USER" -g "$DEPLOY_USER" /root/.ssh/authorized_keys "/home/$DEPLOY_USER/.ssh/authorized_keys"
  echo "copied root's authorized_keys to $DEPLOY_USER"
fi
install -d -o "$DEPLOY_USER" -g "$DEPLOY_USER" "$REPO_DIR"

echo "== checks"
if sshd -T 2>/dev/null | grep -qi '^passwordauthentication yes'; then
  echo "WARNING: SSH password login is ON. Turn it off once key login works for $DEPLOY_USER:"
  echo "         set 'PasswordAuthentication no' in /etc/ssh/sshd_config.d/, then: systemctl reload ssh"
fi

cat <<EOF

Done. Next, as $DEPLOY_USER (ssh $DEPLOY_USER@<this droplet>):
  1. ssh-keygen -t ed25519 -f ~/.ssh/llms_deploy -N ""   and add ~/.ssh/llms_deploy.pub to the
     llms repo on GitHub as a read-only deploy key (Settings > Deploy keys).
  2. GIT_SSH_COMMAND="ssh -i ~/.ssh/llms_deploy" git clone git@github.com:<owner>/llms.git $REPO_DIR
     git -C $REPO_DIR config core.sshCommand "ssh -i ~/.ssh/llms_deploy"
  3. cp $REPO_DIR/portfolio/.env.example $REPO_DIR/portfolio/.env, fill in the keys and change
     every password, then: $REPO_DIR/portfolio/deploy/deploy.sh
EOF
