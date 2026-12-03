#!/bin/bash
# Independent target using the existing Git-pull + systemd workflow.
# Never stops/restarts tracker-tcp, tracker-api, nginx, or touches business DB.
set -euo pipefail
PROJECT_DIR="${FACTORY_PROJECT_DIR:-/opt/tracker}"
cd "$PROJECT_DIR"
if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "ERROR: Working tree has changes; inspect them before deployment."
    exit 1
fi
git branch --show-current
git pull --ff-only
python3 -m unittest discover -s backend/tests -p test_factory_tcp.py
# The installer deliberately uses the checked-in port 8687 only.
if [[ -e .factory.env ]]; then
    echo "ERROR: Custom .factory.env found; use manual deployment and verify configured port."
    exit 1
fi
if ss -lntH 'sport = :8687' | grep -q .; then
    if ! sudo systemctl is-active --quiet tracker-factory; then
        echo "ERROR: TCP 8687 is occupied by another service; nothing was stopped."
        exit 1
    fi
fi
sudo install -o root -g root -m 0644 deploy/tracker-factory.service /etc/systemd/system/tracker-factory.service
sudo systemctl daemon-reload
sudo systemctl restart tracker-factory
sleep 2
if ! sudo systemctl is-active --quiet tracker-factory; then
    sudo journalctl -u tracker-factory -n 50 --no-pager
    exit 1
fi
FACTORY_TCP_PORT=8687 FACTORY_HEALTH_HOST=127.0.0.1 python3 scripts/factory_health.py
echo "Factory 8687 ready; existing 8686 business service unchanged."
