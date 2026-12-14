PREFIX ?= /usr
DESTDIR ?=

.PHONY: install test
install:
	install -Dm755 bin/omascope $(DESTDIR)$(PREFIX)/bin/omascope
	install -d $(DESTDIR)$(PREFIX)/lib/omascope $(DESTDIR)$(PREFIX)/share/omascope
	cp -r lib/. $(DESTDIR)$(PREFIX)/lib/omascope/
	find $(DESTDIR)$(PREFIX)/lib/omascope -type d -name __pycache__ -exec rm -rf {} +
	chmod 755 $(DESTDIR)$(PREFIX)/lib/omascope/bin/*
	cp -r plugins config integrations $(DESTDIR)$(PREFIX)/share/omascope/
	install -Dm644 docs/assets/omascope-icon.svg $(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/omascope.svg
	install -m644 requirements.lock $(DESTDIR)$(PREFIX)/share/omascope/requirements.lock
	install -d $(DESTDIR)$(PREFIX)/share/licenses/omascope $(DESTDIR)$(PREFIX)/share/doc/omascope
	install -m644 LICENSE LICENSES/* $(DESTDIR)$(PREFIX)/share/licenses/omascope/
	install -m644 README.md THIRD_PARTY_NOTICES.md $(DESTDIR)$(PREFIX)/share/doc/omascope/
	cp -r docs $(DESTDIR)$(PREFIX)/share/doc/omascope/

test:
	python3 -m unittest discover -s tests -v
