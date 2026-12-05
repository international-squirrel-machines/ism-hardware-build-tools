#!/usr/bin/env bash
# Install the pinned KiCad CLI wrapper on a GitHub-hosted Linux runner.
set -euo pipefail

bin="$RUNNER_TEMP/ism-kicad-bin"
mkdir -p "$bin"
cat > "$bin/kicad-cli" <<'WRAPPER'
#!/usr/bin/env bash
set -euo pipefail

image=kicad/kicad@sha256:5716d82aa247abdbe512650eb4e8fce5a4031cbbef0a2c8df83208a69fef87b2
exec docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$GITHUB_WORKSPACE,target=$GITHUB_WORKSPACE" \
  --mount "type=bind,source=$RUNNER_TEMP,target=$RUNNER_TEMP" \
  --workdir "$PWD" --entrypoint /bin/bash "$image" -ec '
    export HOME="$(mktemp -d)"
    mkdir -p "$HOME/.config/kicad/8.0"
    cp /usr/share/kicad/template/{sym-lib-table,fp-lib-table} "$HOME/.config/kicad/8.0/"
    exec kicad-cli "$@"
  ' kicad-cli "$@"
WRAPPER
chmod +x "$bin/kicad-cli"
version=$("$bin/kicad-cli" version)
printf '%s\n' "$version"
grep -Eq '^8\.0\.9([.+~-]|$)' <<< "$version"
printf '%s\n' "$bin" >> "$GITHUB_PATH"
# The existing project checker uses mktemp for baseline and plot outputs.
printf 'TMPDIR=%s\n' "$RUNNER_TEMP" >> "$GITHUB_ENV"
