# amlcmd, an Amlogic box's burning mode over USB. OUT is where it goes.
#   make                    amlcmd
#   make install DESTDIR=<root> PREFIX=<prefix>
#                           amlcmd and the udev rule opening the box's USB device to the seat's user
VERSION = 0.1
OUT ?= build
PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
UDEVDIR ?= $(PREFIX)/lib/udev/rules.d
CFLAGS ?= -O2
CFLAGS += -Wall -Wextra
PKG_CONFIG ?= pkg-config

all: $(OUT)/amlcmd

$(OUT)/amlcmd: amlcmd.c
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(shell $(PKG_CONFIG) --cflags libusb-1.0) $(LDFLAGS) -o $@ $< \
		$(shell $(PKG_CONFIG) --libs libusb-1.0)

install: all
	install -Dm755 $(OUT)/amlcmd $(DESTDIR)$(BINDIR)/amlcmd
	install -Dm644 70-amlcmd.rules $(DESTDIR)$(UDEVDIR)/70-amlcmd.rules

clean:
	rm -rf $(OUT)

.PHONY: all install clean
