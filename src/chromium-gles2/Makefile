# The patcher and its tests.
#   make check                       black, pyright and the tests, in uv's environment
#   make test [CHROMIUM=<binary>]    the tests with the system's Python; a whole Chromium too
#                                    when CHROMIUM names one
#   make install DESTDIR=<root> PREFIX=<prefix> [SYSCONFDIR=<dir>]
VERSION = 0.1
PREFIX ?= /usr/local
LIBDIR ?= $(PREFIX)/lib/chromium-gles2
SYSCONFDIR ?= /etc
CHROMIUMDIR ?= $(SYSCONFDIR)/chromium.d
PYTHON ?= python3
TESTS = -m unittest discover -s tests -t .

check:
	uv run black --check .
	uv run pyright -p .
	uv run python $(TESTS)

test:
	CHROMIUM=$(CHROMIUM) $(PYTHON) $(TESTS)

install:
	install -D -m 644 patch.py $(DESTDIR)$(LIBDIR)/patch.py
	install -D -m 644 chromium-flags $(DESTDIR)$(CHROMIUMDIR)/chromium-gles2

.PHONY: check test install
