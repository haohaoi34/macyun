#!/bin/bash
set -euo pipefail

[ "$(uname -s)" = Darwin ] || { echo "Build the MacYun installer on macOS." >&2; exit 1; }
script_dir=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$script_dir/../.." && pwd)
agent="$root/backend/app/agent/agent.sh"
version=$(sed -n 's/^AGENT_VERSION="\([0-9][0-9.]*\)"$/\1/p' "$agent")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
if [ -n "${MACYUN_EXPECTED_TAG:-}" ] && [ "$MACYUN_EXPECTED_TAG" != "mac-agent-v$version" ]; then
  echo "The release tag must match the agent version (mac-agent-v$version)." >&2
  exit 1
fi

output_dir="${1:-$root/dist/mac-agent}"
mkdir -p "$output_dir"
output_dir=$(cd "$output_dir" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/scripts" "$work/components"
install -m 0755 "$script_dir/postinstall" "$work/scripts/postinstall"
install -m 0700 "$agent" "$work/scripts/agent.sh"
install -m 0644 "$script_dir/top.macyun.agent.plist" "$work/scripts/top.macyun.agent.plist"
/bin/bash -n "$work/scripts/agent.sh"
/bin/bash -n "$work/scripts/postinstall"
/usr/bin/plutil -lint "$work/scripts/top.macyun.agent.plist"

pkgbuild --nopayload --scripts "$work/scripts" --identifier top.macyun.agent \
  --version "$version" "$work/components/agent.pkg"
sed "s/@VERSION@/$version/g" "$script_dir/Distribution.xml" > "$work/Distribution.xml"
sign_args=()
if [ -n "${MACYUN_INSTALLER_IDENTITY:-}" ]; then
  sign_args=(--sign "$MACYUN_INSTALLER_IDENTITY")
fi
package="MacYun-Agent-$version.pkg"
productbuild --distribution "$work/Distribution.xml" --resources "$script_dir/resources" \
  --package-path "$work/components" ${sign_args[@]+"${sign_args[@]}"} "$work/$package"

if [ -n "${MACYUN_NOTARY_PROFILE:-}" ]; then
  [ -n "${MACYUN_INSTALLER_IDENTITY:-}" ] || { echo "Notarization requires an Installer signing identity." >&2; exit 1; }
  xcrun notarytool submit "$work/$package" --keychain-profile "$MACYUN_NOTARY_PROFILE" --wait
  xcrun stapler staple "$work/$package"
  xcrun stapler validate "$work/$package"
fi

pkgutil --expand "$work/$package" "$work/inspection"
test -f "$work/inspection/Distribution"
test -e "$work/inspection/agent.pkg"
cp "$work/$package" "$output_dir/$package"
(cd "$output_dir" && /usr/bin/shasum -a 256 "$package" > "$package.sha256")
printf '%s\n' "$output_dir/$package"
