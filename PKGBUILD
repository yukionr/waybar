# SPDX-License-Identifier: MIT

pkgname=waybar
pkgver=0.15.0.r1091.gc15ec02ede43
pkgrel=5
pkgdesc='Pinned Waybar development snapshot with CAVA transparency and dynamic menu labels'
arch=(x86_64)
url='https://github.com/Alexays/Waybar'
license=(MIT)

# Match the installed module set; keep optional features explicit below.
depends=(
  fmt
  glib2-devel
  gtk-layer-shell
  gtkmm3
  jack
  libappindicator-gtk3
  libcava
  libdbusmenu-gtk3
  libevdev
  libinput
  libjack.so
  libjsoncpp.so
  libmpdclient
  libnl
  libpulse
  libsigc++
  libsndio.so
  libsystemd.so
  libupower-glib.so
  libxkbcommon
  playerctl
  spdlog
  upower
  wayland
  wireplumber
)
makedepends=(catch2 cmake meson scdoc wayland-protocols)
optdepends=('otf-font-awesome: Icons used by the upstream default configuration')
provides=(waybar-cava)
conflicts=(waybar-cava)
backup=(etc/xdg/waybar/config.jsonc etc/xdg/waybar/style.css)

_commit=c15ec02ede4343592a59eb5c2ff4443c9c045f7c
_source_dir="Waybar-${_commit}"
_patches=(
  cava-alpha.patch
  cava-gradient.patch
  custom-menu-labels.patch
  hyprland-lua-quoting.patch
  build-warning-fixes.patch
)
source=(
  "waybar-${_commit}.tar.gz::https://github.com/Alexays/Waybar/archive/${_commit}.tar.gz"
  "${_patches[@]}"
  waybar_alpha.frag
  LICENSE
  LICENSE.Waybar
  LICENSE.CAVA
)
sha256sums=(
  'd1d8f5ea14e3449bc3a45abd8d3063d73c0ea24f05accd0a0619a0899ae30a56'
  'd1f254a8bc20550c877588e974021165d535ab1928ba25bb6b32760b53712e4e'
  '0606ad2d8cc76af3c2cb695121a98777fa87e22d7389ef1f0aa2ef7a0c9915be'
  '4c11e9349f2fa9868e1661a5748d6ae836593f9cceafc1741bf1cd43ac8eef3e'
  'bf5368c7a37e5668bc7f1dafd983f48908d7de5994257ca534fb73edf66c32df'
  'f787c5deac7f422d510441de4b771ab993d99235c57d6352361f5963b1277b5c'
  '27dfd7b9e3b9b475e3accaa339bf0d8ce539346e4cfcb23a4215f9b4518d0739'
  'da683b6e221a724751ed0239284af7723c92e6fe1cc2a15e836b7321a35975c4'
  'cf9f7af35361d9e0af784fb60a1ed8be5bb939233fbd70671575a90e458db00e'
  '71bb3ae8c4dcaf2702a76bb5fddddfb2992e474c9c8ea53d2e2d2306b1a97920'
)

prepare() {
  local patch_file
  for patch_file in "${_patches[@]}"; do
    patch --directory="$srcdir/$_source_dir" --strip=1 --batch --forward --fuzz=0 \
      --input="$srcdir/$patch_file"
  done
}

build() {
  local meson_options=(
    --prefix=/usr
    --sysconfdir=/etc
    --buildtype=plain
    --auto-features=disabled
    --wrap-mode=nodownload
    -Dexperimental=true
  )
  local feature
  for feature in cava dbusmenu-gtk jack libevdev libinput libnl libudev logind \
                 man-pages mpd mpris pipewire pulseaudio rfkill sndio systemd \
                 tests upower_glib wireplumber; do
    meson_options+=("-D$feature=enabled")
  done
  meson setup "$srcdir/$_source_dir/build" "$srcdir/$_source_dir" "${meson_options[@]}"
  meson compile -C "$srcdir/$_source_dir/build"
}

check() {
  meson test -C "$srcdir/$_source_dir/build" --print-errorlogs
}

package() {
  meson install -C "$srcdir/$_source_dir/build" --destdir "$pkgdir" --no-rebuild
  install -Dm644 "$srcdir/waybar_alpha.frag" \
    "$pkgdir/usr/share/waybar/shaders/waybar_alpha.frag"
  printf '%s\n' "$_commit" > "$pkgdir/usr/share/waybar/upstream-revision"

  local license_dir="$pkgdir/usr/share/licenses/$pkgname"
  install -Dm644 "$srcdir/$_source_dir/LICENSE" "$license_dir/LICENSE"
  install -m644 "$srcdir/LICENSE" "$license_dir/LOCAL-MIT.txt"
  install -m644 "$srcdir/LICENSE.Waybar" "$srcdir/LICENSE.CAVA" "$license_dir/"
}
