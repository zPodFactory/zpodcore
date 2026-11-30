#!/bin/zsh

ZPODFACTORY_CONFIG_FILE="/etc/zpodfactory.config"
# Bumped when this script changes what it installs; recorded on the appliance
# (/var/lib/zpodfactory/stack-version) and shown by zpodweb's About page.
ZPODFACTORY_STACK_VERSION="2026.11.13"
HOST_STATUS_DIR="/var/lib/zpodfactory"

log() {
    local message="$1"                           # The message to log
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S') # Current timestamp

    echo "$message"
    # Append the timestamp and message to the CONFIG_FILE

    echo "[$timestamp] $message" >>$ZPODFACTORY_CONFIG_FILE
}

appliance_install_uv() {
    # uv is the Python package & toolchain manager used by every zpodcore
    # subproject (replaces the old pyenv + poetry combo). We install it
    # here so it is available early in the boot sequence for every
    # subsequent function that needs Python tooling (zpodcore itself,
    # zpod-vcf-deployer, etc.). Requires internet access — call after
    # appliance_check_internet_access.
    #
    # IMPORTANT: this function is called at firstboot from a systemd
    # unit with a sparse environment. $HOME may be unset, and the
    # interactive shell init files (~/.zshrc, ~/.bashrc) that the uv
    # installer patches are NOT sourced by this non-interactive script.
    # The function must therefore guarantee that `uv` is on PATH and
    # callable in the current process before returning.

    local uv_bin_dir="$HOME/.local/bin"
    local uv_bin="$uv_bin_dir/uv"

    if command -v uv &>/dev/null; then
        log "uv already installed ($(uv --version 2>/dev/null)). Skipping install."
    else
        log "Installing uv..."
        # Pin the install location explicitly — the installer respects
        # UV_INSTALL_DIR and XDG_BIN_HOME. Being explicit means we know
        # exactly where the binary lands regardless of the invoking
        # user's XDG env (or lack thereof).
        UV_INSTALL_DIR="$uv_bin_dir" \
            curl -LsSf https://astral.sh/uv/install.sh | sh &>> "$ZPODFACTORY_CONFIG_FILE" || {
            log "Failed to install uv."
            exit 1
        }
    fi

    # Verify the binary actually landed on disk before we touch PATH —
    # this catches a silent installer failure that `command -v` wouldn't
    # catch until after we rehash.
    if [[ ! -x "$uv_bin" ]]; then
        log "uv binary not found at $uv_bin after install. Aborting."
        exit 1
    fi

    # Prepend the install dir to PATH for the current process so every
    # subsequent function in this script sees `uv`.
    case ":$PATH:" in
        *":$uv_bin_dir:"*) ;;
        *) export PATH="$uv_bin_dir:$PATH" ;;
    esac

    # Flush zsh's command hash table — without this, a later bare `uv`
    # call can still resolve to a stale "command not found" cache entry
    # even though PATH is now correct.
    rehash 2>/dev/null || hash -r 2>/dev/null || true

    # Also persist PATH into ~/.zshrc for future interactive shells on
    # the appliance (post-firstboot operator logins). The uv installer
    # usually handles this itself, but we make it explicit and
    # idempotent so it survives re-runs and older installer scripts.
    if [[ -f "$HOME/.zshrc" ]] && ! grep -q 'HOME/.local/bin' "$HOME/.zshrc"; then
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zshrc"
    fi

    # Final sanity check — uv must be callable via PATH lookup, not just
    # via absolute path, because later code uses bare `uv` invocations.
    if ! command -v uv &>/dev/null; then
        log "uv is not on PATH after install (PATH=$PATH). Aborting."
        exit 1
    fi

    log "uv installed and on PATH: $(uv --version) at $(command -v uv)"
}

# Function to configure zPodFactory
appliance_config_zpodfactory() {
    log "Configuring zPodFactory..."
    # Your zPodFactory configuration commands here

    # Update apt repositories
    apt-get -qq update &>> $ZPODFACTORY_CONFIG_FILE

    # Install docker and docker compose plugins for zPodFactory App stack
    apt-get -qq install \
     -o Dpkg::Progress-Fancy="0" \
     -o APT::Color="0" \
     -o Dpkg::Use-Pty="0" \
     -y docker-ce docker-compose-plugin &>> $ZPODFACTORY_CONFIG_FILE

    # Install system packages needed by zPodFactory:
    #  - git: cloning zpodcore
    #  - gcc + libpq-dev: required by `uv sync` on the host when
    #    psycopg2 (used by zpodapi and zpodengine) resolves to a source
    #    distribution. psycopg2's setup.py invokes `cc` directly;
    #    installing gcc creates the /usr/bin/cc alternative link.
    #  - just, bc: justfile runner + column math in the justfile itself
    apt-get -qq install \
     -o Dpkg::Progress-Fancy="0" \
     -o APT::Color="0" \
     -o Dpkg::Use-Pty="0" \
     -y git gcc libpq-dev just bc &>> $ZPODFACTORY_CONFIG_FILE

    # NOTE: uv is installed earlier in main() by appliance_install_uv.
    # uv manages the Python toolchain itself (no pyenv, no system-level
    # python3-dev build chain), so build-essential/libssl-dev/etc. are
    # no longer needed on the appliance.

    # Create root directory for project
    mkdir -p ~/git

    # Clone zPodFactory main repository
    log "Cloning zPodFactory main repository ($OVF_GIT_REPOSITORY, branch: $OVF_GIT_BRANCH)..."
    git clone -q "$OVF_GIT_REPOSITORY" --branch "$OVF_GIT_BRANCH" ~/git/zpodcore &>/dev/null

    # Create one uv-managed virtualenv per subproject. Each subproject
    # is released independently and pins its own Python interpreter via
    # `requires-python`; `uv sync --frozen` downloads the matching
    # CPython build automatically (no pyenv compile step).
    for i in zpodsdk zpodapi zpodengine zpodcli; do
        cd ~/git/zpodcore/$i
        log "Running uv sync for $i..."
        uv sync --frozen &>> "$ZPODFACTORY_CONFIG_FILE"
    done

    cd ~/git/zpodcore

    # Set default env to VM settings
    log "Setting up default environment for docker compose stack..."

    cp .env.default .env
    sed -i "s/X.X.X.X/$OVF_IPADDRESS/g" .env

    # Start the zPodFactory services
    log "Building Docker Compose images..."
    docker compose build -q

    log "Starting Docker Compose zPodFactory stack..."

    # Set terminal width to acceptable size for clean logs as this is launched in a script
    export COLUMNS=140
    just -q zpodcore-start-background

    sleep 10

    # Set zcli default entry/token for potential early troubleshooting.
    TOKEN=$(docker compose logs | grep zpodapi | grep 'API Token:' | awk '{ print $5 }' | tr -d '\r')

    just zcli factory add zpodfactory -s http://$OVF_IPADDRESS:8000 -t $TOKEN -a &>> $ZPODFACTORY_CONFIG_FILE


    # Execute first flow to prep prefect
    # This avoids the unique key error "uq_configuration__key" problem when scheduling a lot of deployments to run at the same time
    log "Executing first deployment workflow to prep prefect..."
    just -q zpodengine-cmd python src/zpodengine/flow_init.py

    log "Creating zPodFactory Engine deployments workflows in Prefect..."
    just -q zpodengine-deploy-all


    just zcli setting update zpodfactory_host -v $OVF_IPADDRESS &>> $ZPODFACTORY_CONFIG_FILE
    just zcli setting update zpodfactory_default_domain -v $OVF_DOMAIN &>> $ZPODFACTORY_CONFIG_FILE

    # zpodfactory_ssh_key: use OVF value if set, otherwise generate a key pair for the current user
    mkdir -p "$HOME/.ssh"
    chmod 700 "$HOME/.ssh"
    if [[ -n "$OVF_SSHKEY" ]]; then
        zpodfactory_ssh_key="$OVF_SSHKEY"
    else
        keytype="rsa"
        priv_key="$HOME/.ssh/zpodfactory_$keytype"
        pub_key="$HOME/.ssh/zpodfactory_$keytype.pub"
        if [[ ! -f "$priv_key" ]]; then
            ssh-keygen -t "$keytype" -b 4096 -f "$priv_key" -N "" -q
            log "Generated zPodFactory SSH key at $priv_key"
        fi
        zpodfactory_ssh_key=$(cat "$pub_key")

        # SSH config: use generated zpodfactory key for hosts in the default domain
        {
            [[ -f "$HOME/.ssh/config" ]] && echo ""
            echo "Host *.$OVF_DOMAIN"
            echo "    StrictHostKeyChecking no"
            echo "    IdentityFile $priv_key"
        } >> "$HOME/.ssh/config"
        chmod 600 "$HOME/.ssh/config"
        log "Updated \$HOME/.ssh/config for *.$OVF_DOMAIN"
    fi
    just zcli setting update zpodfactory_ssh_key -v "$zpodfactory_ssh_key" &>> $ZPODFACTORY_CONFIG_FILE

    # Add Default library
    just zcli library create default -u https://github.com/zpodfactory/zpodlibrary -d "Default zPodFactory library" &>> $ZPODFACTORY_CONFIG_FILE

    # Enable component zcore
    just zcli component enable zcore-13.7 &>> $ZPODFACTORY_CONFIG_FILE

    # Store API token for zpodweb and zpod-vcf-deployer (from .zclirc written by zcli factory add)
    local zclirc="$HOME/.config/zcli/.zclirc"
    if [[ -f "$zclirc" ]]; then
        ZPOD_API_TOKEN=$(grep 'zpod_api_token' "$zclirc" 2>/dev/null | cut -d "=" -f 2 | tr -d '\r' | xargs)
    fi

    log "zPodFactory setup complete."
}

appliance_config_zpodweb_ui() {
    log "Configuring zPodFactory Web UI (zpodweb)..."

    local repo_dir=~/git/zpodweb

    if [[ ! -d "$repo_dir/.git" ]]; then
        # Same branch as zpodcore (OVF guestinfo.git_branch), main when zpodweb has no such branch
        local repo_url=https://github.com/zPodFactory/zpodweb
        local branch="${OVF_GIT_BRANCH:-main}"
        if ! git ls-remote --exit-code --heads "$repo_url" "$branch" &>/dev/null; then
            log "zpodweb has no branch $branch, using main."
            branch=main
        fi
        log "Cloning zpodweb repository (branch: $branch)..."
        git clone -q --branch "$branch" "$repo_url" "$repo_dir" &>> "$ZPODFACTORY_CONFIG_FILE" || {
            log "Failed to clone zpodweb repository."
            return 1
        }
    else
        log "zpodweb repository already present. Skipping clone."
    fi

    cd "$repo_dir" || {
        log "Failed to enter zpodweb directory."
        return 1
    }

    if [[ ! -f ".env" && -f ".env.example" ]]; then
        log "Creating .env from .env.example for zpodweb..."
        cp .env.example .env
    elif [[ ! -f ".env" ]]; then
        log "Creating empty .env for zpodweb (no .env.example found)..."
        touch .env
    fi

    # Configure API URL
    if grep -q '^ZPODWEB_DEFAULT_ZPODFACTORY_API_URL=' .env; then
        sed -i "s|^ZPODWEB_DEFAULT_ZPODFACTORY_API_URL=.*$|ZPODWEB_DEFAULT_ZPODFACTORY_API_URL=http://$OVF_IPADDRESS:8000|" .env
    fi

    # Set API token (from ZPOD_API_TOKEN set by appliance_config_zpodfactory)
    if [[ -n "$ZPOD_API_TOKEN" ]]; then
        if grep -q '^ZPODWEB_DEFAULT_ZPODFACTORY_API_TOKEN=' .env; then
            sed -i "s|^ZPODWEB_DEFAULT_ZPODFACTORY_API_TOKEN=.*$|ZPODWEB_DEFAULT_ZPODFACTORY_API_TOKEN=$ZPOD_API_TOKEN|" .env
        else
            echo "ZPODWEB_DEFAULT_ZPODFACTORY_API_TOKEN=$ZPOD_API_TOKEN" >> .env
        fi
        log "Set ZPODWEB_DEFAULT_ZPODFACTORY_API_TOKEN from ZPOD_API_TOKEN."
    fi

    # Start zpodweb Docker Compose stack
    if [[ -f "docker-compose.yml" ]]; then
        log "Starting zpodweb Docker Compose stack..."
        docker compose up -d &>> "$ZPODFACTORY_CONFIG_FILE" || log "Failed to start zpodweb Docker Compose stack."
    else
        log "No docker-compose.yml found for zpodweb, skipping stack startup."
    fi
}

appliance_config_vcf_offline_depot() {
    log "Preparing VCF offline depot..."

    local repo_dir=~/git/doc-vcf-offlinedepot

    if [[ ! -d "$repo_dir/.git" ]]; then
        log "Cloning doc-vcf-offlinedepot repository..."
        git clone -q https://github.com/tsugliani/doc-vcf-offlinedepot "$repo_dir" &>> "$ZPODFACTORY_CONFIG_FILE" || {
            log "Failed to clone doc-vcf-offlinedepot repository."
            return 1
        }
    else
        log "doc-vcf-offlinedepot repository already present. Skipping clone."
    fi


    # Ensure depot root directory exists (used later by UMDS / VCF tooling)
    mkdir -p /depot

    # Ensure the service-network exists for external compose stacks in the repo
    if ! docker network ls --format '{{.Name}}' | grep -q '^service-network$'; then
        log "Creating Docker network service-network..."
        docker network create service-network &>> "$ZPODFACTORY_CONFIG_FILE" || log "Failed to create Docker network service-network."
    else
        log "Docker network service-network already exists."
    fi

    log "VCF offline depot repository ready."
}

appliance_config_zpod_vcf_deployer() {
    log "Configuring zPod VCF Deployer..."

    local repo_dir=~/git/zpod-vcf-deployer

    if [[ ! -d "$repo_dir/.git" ]]; then
        log "Cloning zpod-vcf-deployer repository..."
        git clone -q https://github.com/zPodFactory/zpod-vcf-deployer "$repo_dir" &>> "$ZPODFACTORY_CONFIG_FILE" || {
            log "Failed to clone zpod-vcf-deployer repository."
            return 1
        }
    else
        log "zpod-vcf-deployer repository already present. Skipping clone."
    fi

    cd "$repo_dir" || {
        log "Failed to enter zpod-vcf-deployer directory."
        return 1
    }

    if [[ ! -f ".env" && -f "env_example.txt" ]]; then
        log "Creating .env from env_example.txt for zpod-vcf-deployer..."
        cp env_example.txt .env
    fi

    # Configure base URL to local zPodFactory
    if grep -q '^ZPODFACTORY_BASE_URL=' .env; then
        sed -i "s|^ZPODFACTORY_BASE_URL=.*$|ZPODFACTORY_BASE_URL=http://$OVF_IPADDRESS:8000|" .env
    fi

    # Configure offline depot hostname (FQDN)
    local depot_fqdn="$OVF_HOSTNAME.$OVF_DOMAIN"
    if grep -q '^VCF_OFFLINE_DEPOT_HOSTNAME=' .env; then
        sed -i "s|^VCF_OFFLINE_DEPOT_HOSTNAME=.*$|VCF_OFFLINE_DEPOT_HOSTNAME=$depot_fqdn|" .env
    fi

    # Configure offline depot username (static)
    if grep -q '^VCF_OFFLINE_DEPOT_USERNAME=' .env; then
        sed -i "s|^VCF_OFFLINE_DEPOT_USERNAME=.*$|VCF_OFFLINE_DEPOT_USERNAME=secure|" .env
    fi

    # Set API token (from ZPOD_API_TOKEN set by appliance_config_zpodfactory)
    if [[ -n "$ZPOD_API_TOKEN" ]]; then
        if grep -q '^ZPODFACTORY_ACCESS_TOKEN=' .env; then
            sed -i "s|^ZPODFACTORY_ACCESS_TOKEN=.*$|ZPODFACTORY_ACCESS_TOKEN=$ZPOD_API_TOKEN|" .env
        fi
        log "Set ZPODFACTORY_ACCESS_TOKEN from ZPOD_API_TOKEN."
    fi

    log "zpod-vcf-deployer ready."
}

appliance_config_wireguard() {
    if [[ "${OVF_SETUP_WIREGUARD:l}" != "true" ]]; then
        log "Wireguard setup disabled..."
        return 1
    fi

    log "Setting up Wireguard..."

    mkdir -p ~/wireguard
    cp ~/docker-compose.wireguard.yml ~/wireguard/docker-compose.yml

    sed -i "s/HOSTNAME/$OVF_HOSTNAME/g" ~/wireguard/docker-compose.yml
    sed -i "s/IPADDRESS/$OVF_IPADDRESS/g" ~/wireguard/docker-compose.yml
    sed -i "s/DOMAIN/$OVF_DOMAIN/g" ~/wireguard/docker-compose.yml

    # log "Launching Wireguard Docker Compose Stack..."
    # cd ~/wireguard
    # docker compose up -d

    rm -f ~/docker-compose.wireguard.yml
}

# Host status for zpodweb (Factory and About pages): uptime, kernel, pending
# reboot, upgradable packages, unattended-upgrades. A systemd timer writes
# $HOST_STATUS_DIR/host-status.json at boot (+2 min), hourly, and after every
# apt/dpkg run (APT hook); zpodapi mounts the directory read-only. Report only:
# nothing is upgraded or rebooted. Idempotent: re-running rewrites the same files.
# Existing appliances: sudo zsh zpodfactory-stack.sh --host-status
appliance_config_host_status() {
    log "Configuring host status reporting..."
    mkdir -p "$HOST_STATUS_DIR"
    echo "$ZPODFACTORY_STACK_VERSION" > "$HOST_STATUS_DIR/stack-version"

    cat > /usr/local/sbin/zpodfactory-host-status <<'HOSTSTATUS'
#!/bin/bash
# Writes the host's update and reboot status as JSON, atomically. Installed by
# zpodcore appliance/bootstrap/zpodfactory-stack.sh (appliance_config_host_status).
set -u
DIR="${HOST_STATUS_DIR:-/var/lib/zpodfactory}"
OUT="$DIR/host-status.json"
q() { printf '"%s"' "$(printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g')"; }
arr() { local first=1; printf '['; while IFS= read -r x; do [ -z "$x" ] && continue; [ $first = 1 ] || printf ','; first=0; q "$x"; done; printf ']'; }

uptime_s=$(cut -d' ' -f1 /proc/uptime | cut -d. -f1)
kernel=$(uname -r)
installed=$(ls -1 /boot/vmlinuz-* 2>/dev/null | sed 's|/boot/vmlinuz-||' | sort -V | tail -1)
reboot=false; [ -f /var/run/reboot-required ] && reboot=true
reboot_pkgs=$(cat /var/run/reboot-required.pkgs 2>/dev/null | sort -u)
reboot_since=$( [ -f /var/run/reboot-required ] && date -u -d "@$(stat -c %Y /var/run/reboot-required)" +%FT%TZ || true)
# what apt knows since its last update (unattended-upgrades refreshes the lists daily)
upgradable=$(apt list --upgradable 2>/dev/null | sed -n 's|^\([^/]*\)/\([^ ]*\) \([^ ]*\) .*|\1 \2 \3|p')
names=$(printf '%s\n' "$upgradable" | awk 'NF{print $1}')
security=$(printf '%s\n' "$upgradable" | awk 'NF && $2 ~ /security/ {print $1}')
# Debian's own (unattended-upgrades territory) vs third-party repos (docker, ...): the candidate's source
debian=$(for p in $names; do apt-cache policy "$p" 2>/dev/null | sed -n '/Version table/{n;n;p;q}' | grep -qE 'deb\.debian\.org|security\.debian\.org' && echo "$p"; done)
# per package: suite, candidate and installed version ("name suite candidate installed" per line)
versions=$(apt list --upgradable 2>/dev/null | sed -n 's|^\([^/]*\)/\([^ ]*\) \([^ ]*\) .*\[upgradable from: \([^]]*\)\].*|\1 \2 \3 \4|p')
vobj() { local first=1; printf '{'; while read -r n su to fr; do [ -z "$n" ] && continue; [ $first = 1 ] || printf ','; first=0; printf '%s:{"suite":%s,"candidate":%s,"installed":%s}' "$(q "$n")" "$(q "$su")" "$(q "$to")" "$(q "$fr")"; done; printf '}'; }
lists=$(stat -c %Y /var/lib/apt/lists/partial 2>/dev/null || echo 0)
unattended=false
apt-config dump 2>/dev/null | grep -q 'APT::Periodic::Unattended-Upgrade "1"' && unattended=true
ua_log=/var/log/unattended-upgrades/unattended-upgrades.log
ua_last=$( [ -f $ua_log ] && date -u -d "@$(stat -c %Y $ua_log)" +%FT%TZ || true)
installed_at=$( [ -f /etc/zpodfactory.config ] && date -u -d "@$(stat -c %W /etc/zpodfactory.config 2>/dev/null | sed 's/^0$//;s/^-.*//' || true)" +%FT%TZ 2>/dev/null || true)
stack=$(cat "$DIR/stack-version" 2>/dev/null)

mkdir -p "$DIR"
tmp=$(mktemp "$DIR/.host-status.XXXXXX")
{
  printf '{'
  printf '"generated_at":%s,' "$(q "$(date -u +%FT%TZ)")"
  printf '"hostname":%s,' "$(q "$(hostname)")"
  printf '"uptime_seconds":%s,' "${uptime_s:-0}"
  printf '"kernel_running":%s,"kernel_installed":%s,' "$(q "$kernel")" "$(q "$installed")"
  printf '"reboot_required":%s,"reboot_packages":%s,"reboot_required_since":%s,' "$reboot" "$(printf '%s\n' "$reboot_pkgs" | arr)" "$(q "$reboot_since")"
  printf '"upgradable":%s,"security":%s,"debian":%s,' "$(printf '%s\n' "$names" | arr)" "$(printf '%s\n' "$security" | arr)" "$(printf '%s\n' "$debian" | arr)"
  printf '"versions":%s,' "$(printf '%s\n' "$versions" | vobj)"
  printf '"apt_lists_at":%s,' "$(q "$(date -u -d "@$lists" +%FT%TZ)")"
  printf '"unattended_upgrades":%s,"unattended_last_run":%s,' "$unattended" "$(q "$ua_last")"
  printf '"installed_at":%s,"stack_version":%s' "$(q "$installed_at")" "$(q "$stack")"
  printf '}\n'
} > "$tmp" && chmod 644 "$tmp" && mv -f "$tmp" "$OUT"
HOSTSTATUS
    chmod 755 /usr/local/sbin/zpodfactory-host-status

    cat > /etc/systemd/system/zpodfactory-host-status.service <<'UNIT'
[Unit]
Description=zPodFactory host status (updates, reboot) for zpodweb

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/zpodfactory-host-status
UNIT

    cat > /etc/systemd/system/zpodfactory-host-status.timer <<'UNIT'
[Unit]
Description=zPodFactory host status, at boot and hourly

[Timer]
OnBootSec=2min
OnUnitActiveSec=1h
Persistent=true

[Install]
WantedBy=timers.target
UNIT

    # after every apt/dpkg run (manual or unattended), so the page catches up at once
    cat > /etc/apt/apt.conf.d/99zpodfactory-host-status <<'APT'
DPkg::Post-Invoke { "systemctl start --no-block zpodfactory-host-status.service >/dev/null 2>&1 || true"; };
APT

    systemctl daemon-reload
    systemctl enable --now zpodfactory-host-status.timer &>> "$ZPODFACTORY_CONFIG_FILE"
    systemctl start zpodfactory-host-status.service &>> "$ZPODFACTORY_CONFIG_FILE" || log "Host status: first run failed."
    log "Host status reporting ready ($HOST_STATUS_DIR/host-status.json)."
}

# Main execution logic
main() {
    appliance_config_host_status
    appliance_install_uv
    appliance_config_zpodfactory
    appliance_config_zpodweb_ui
    appliance_config_vcf_offline_depot
    appliance_config_zpod_vcf_deployer
    appliance_config_wireguard

    log "zPodFactory setup complete"
}

# Invoke the main function; --host-status installs only the host status reporting
# (existing appliances: the rest of this script runs at first boot only)
case "${1:-}" in
--host-status)
    appliance_config_host_status
    ;;
"")
    main
    ;;
*)
    echo "Usage: $0 [--host-status]"
    exit 1
    ;;
esac
