#!/bin/sh
# Installs mk853 to ~/.local/bin. Run with sudo to also install the udev rule.
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$(id -u)" = 0 ]; then
    cp "$DIR/70-mk853.rules" /etc/udev/rules.d/
    udevadm control --reload-rules && udevadm trigger
    echo "udev rule installed"
    HOME_DIR=$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)
    OWNER=${SUDO_USER:-root}
else
    HOME_DIR=$HOME; OWNER=$(id -un)
fi
install -D -m 755 "$DIR/mk853.py" "$HOME_DIR/.local/bin/mk853"
chown "$OWNER" "$HOME_DIR/.local/bin/mk853" 2>/dev/null || true
echo "installed $HOME_DIR/.local/bin/mk853 - try: mk853 show"
