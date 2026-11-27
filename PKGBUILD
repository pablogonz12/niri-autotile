pkgname=niri-autotile
pkgver=4.1.0
pkgrel=1
pkgdesc="Automatic column filling for niri"
arch=('any')
url="https://github.com/pablogonz12/niri-autotile"
license=('MIT')
depends=('python' 'niri')
source=("niri-autotile" "niri-autotile.service" "LICENSE")
sha256sums=('SKIP' 'SKIP' 'SKIP')

package() {
  install -Dm644 "$srcdir/niri-autotile" "$pkgdir/usr/lib/niri-autotile/niri_autotile.py"
  python -m compileall -q -d /usr/lib/niri-autotile "$pkgdir/usr/lib/niri-autotile"
  printf '#!/usr/bin/env -S python3 -I -S\nimport sys\nsys.path.insert(0, "/usr/lib/niri-autotile")\nimport niri_autotile\nsys.exit(niri_autotile.main())\n' |
    install -Dm755 /dev/stdin "$pkgdir/usr/bin/niri-autotile"
  sed 's|%h/.local/bin/niri-autotile|/usr/bin/niri-autotile|' "$srcdir/niri-autotile.service" |
    install -Dm644 /dev/stdin "$pkgdir/usr/lib/systemd/user/niri-autotile.service"
  install -Dm644 "$srcdir/LICENSE" "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
