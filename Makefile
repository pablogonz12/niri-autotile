PREFIX ?= $(HOME)/.local
UNITDIR ?= $(HOME)/.config/systemd/user
LIBDIR ?= $(PREFIX)/lib/niri-autotile
PYTHON ?= python3

.PHONY: install uninstall test
# The program is installed as a module with a byte-compiled cache plus a tiny
# launcher, so keybind commands don't recompile ~800 lines on every press.
install:
	install -Dm644 niri-autotile "$(DESTDIR)$(LIBDIR)/niri_autotile.py"
	$(PYTHON) -m compileall -q -d "$(LIBDIR)" "$(DESTDIR)$(LIBDIR)"
	printf '#!/usr/bin/env -S python3 -I -S\nimport sys\nsys.path.insert(0, "%s")\nimport niri_autotile\nsys.exit(niri_autotile.main())\n' "$(LIBDIR)" > launcher.tmp
	install -Dm755 launcher.tmp "$(DESTDIR)$(PREFIX)/bin/niri-autotile"
	rm -f launcher.tmp
	install -Dm644 niri-autotile.service "$(DESTDIR)$(UNITDIR)/niri-autotile.service"

uninstall:
	rm -f "$(DESTDIR)$(PREFIX)/bin/niri-autotile" "$(DESTDIR)$(UNITDIR)/niri-autotile.service"
	rm -rf "$(DESTDIR)$(LIBDIR)"

test:
	$(PYTHON) -m unittest discover -s tests
