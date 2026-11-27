PREFIX ?= $(HOME)/.local
UNITDIR ?= $(HOME)/.config/systemd/user

.PHONY: install uninstall test
install:
	install -Dm755 niri-autotile "$(DESTDIR)$(PREFIX)/bin/niri-autotile"
	install -Dm644 niri-autotile.service "$(DESTDIR)$(UNITDIR)/niri-autotile.service"

uninstall:
	rm -f "$(DESTDIR)$(PREFIX)/bin/niri-autotile" "$(DESTDIR)$(UNITDIR)/niri-autotile.service"

test:
	python3 -m unittest discover -s tests
