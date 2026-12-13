#!/bin/sh
# Build dist/openheatsync_<version>-<revision>_all.deb from this source tree.
# Needs: python3 with setuptools (>= 77), dpkg-deb. No network.
set -eu

root=$(cd "$(dirname "$0")/../.." && pwd)
version=$(python3 -c "import tomllib; print(tomllib.load(open('$root/pyproject.toml', 'rb'))['project']['version'])")
debversion="$version-${DEB_REVISION:-1}"   # DEB_REVISION: bump for packaging-only changes
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
pkg="$work/pkg"

# 1. wheel, unpacked where Debian keeps Python modules for every python3 version
(cd "$root" && python3 -c "from setuptools import build_meta as b; print(b.build_wheel('$work/wheel'))" >/dev/null)
site="$pkg/usr/lib/python3/dist-packages"
mkdir -p "$site"
python3 -I -m zipfile -e "$work"/wheel/*.whl "$site"
distinfo="$site/openheatsync-$version.dist-info"
rm -f "$distinfo/RECORD"          # owned by dpkg: pip must not uninstall it
echo dpkg > "$distinfo/INSTALLER"
rm -rf "$site/openheatsync.egg-info" "$root/src/openheatsync.egg-info" "$root/build"

# 2. command, udev rule, user service, docs
install -D -m 755 /dev/stdin "$pkg/usr/bin/openheatsync" <<'PY'
#!/usr/bin/python3
import sys

from openheatsync.cli import main

sys.exit(main())
PY
install -D -m 644 "$root/packaging/linux/60-openheatsync.rules" "$pkg/usr/lib/udev/rules.d/60-openheatsync.rules"
install -D -m 644 "$root/packaging/deb/openheatsync.service" "$pkg/usr/lib/systemd/user/openheatsync.service"
install -D -m 644 "$root/packaging/deb/io.github.muhep06.openheatsync.metainfo.xml" \
    "$pkg/usr/share/metainfo/io.github.muhep06.openheatsync.metainfo.xml"
install -D -m 644 "$root/packaging/deb/copyright" "$pkg/usr/share/doc/openheatsync/copyright"
install -D -m 644 "$root/README.md" "$pkg/usr/share/doc/openheatsync/README.md"
install -D -m 644 "$root/docs/protocol.md" "$pkg/usr/share/doc/openheatsync/protocol.md"
gzip -9n -c "$root/CHANGELOG.md" > "$pkg/usr/share/doc/openheatsync/changelog.gz"

# 3. control files
mkdir -p "$pkg/DEBIAN"
size=$(du -sk --exclude=DEBIAN "$pkg" | cut -f1)
sed -e "s/@VERSION@/$debversion/" -e "s/@SIZE@/$size/" "$root/packaging/deb/DEBIAN/control" > "$pkg/DEBIAN/control"
for f in postinst prerm postrm; do
    install -m 755 "$root/packaging/deb/DEBIAN/$f" "$pkg/DEBIAN/$f"
done
find "$pkg" -type d -exec chmod 755 {} +
find "$pkg/usr" -type f -exec chmod 644 {} +
chmod 755 "$pkg/usr/bin/openheatsync"

mkdir -p "$root/dist"
out="$root/dist/openheatsync_${debversion}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$pkg" "$out" >/dev/null
echo "$out"
