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
  install -Dm755 "$srcdir/niri-autotile" "$pkgdir/usr/bin/niri-autotile"
  sed 's|%h/.local/bin/niri-autotile|/usr/bin/niri-autotile|' "$srcdir/niri-autotile.service" |
    install -Dm644 /dev/stdin "$pkgdir/usr/lib/systemd/user/niri-autotile.service"
  install -Dm644 "$srcdir/LICENSE" "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
