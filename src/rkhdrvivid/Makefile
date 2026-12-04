# The library, its image tool and its tests. OUT is where they go.
#   make                    librkhdrvivid.a and rkhdrvivid-image
#   make example            every case example.c sets up, built and run
#   make tests              the tests and bionic's shims, built for the target (Linux arm64)
#   make check TARGET=<user@host> STOCK=<libhdr_params_parser.so>
#                           both tests on the target over ssh, against the stock library,
#                           then cleaned off it
#   make install DESTDIR=<root> PREFIX=<prefix> LIBDIR=<libdir>
#                           the library, its header and pkg-config file, the image tool
VERSION = 0.1
OUT ?= build
PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
LIBDIR ?= $(PREFIX)/lib
INCLUDEDIR ?= $(PREFIX)/include
CC ?= gcc
CFLAGS ?= -O2 -Wall
# the port matches the stock library bit for bit only without fused multiply-adds
CFLAGS += -ffp-contract=off
SHIM_FLAGS = -O2 -shared -fPIC -Wl,--version-script=test/shim/version.map

LIB = $(OUT)/librkhdrvivid.a
TOOLS = $(OUT)/rkhdrvivid-image
TESTS = $(OUT)/units $(OUT)/end_to_end $(OUT)/loadable \
	$(OUT)/libc.so $(OUT)/libm.so $(OUT)/libdl.so

all: $(LIB) $(TOOLS)
tests: $(TESTS)

$(OUT):
	mkdir -p $@

$(OUT)/rkhdrvivid.o: rkhdrvivid.c rkhdrvivid.h tables.h | $(OUT)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c -o $@ $<

$(LIB): $(OUT)/rkhdrvivid.o
	$(AR) rcs $@ $^

$(OUT)/rkhdrvivid-image: rkhdrvivid-image.c $(LIB)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $^ -lm

$(OUT)/example: example.c $(LIB)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $^ -lm

example: $(OUT)/example
	$<

$(OUT)/rkhdrvivid.pc: rkhdrvivid.pc.in | $(OUT)
	sed -e 's|@VERSION@|$(VERSION)|' -e 's|@LIBDIR@|$(LIBDIR)|' -e 's|@INCLUDEDIR@|$(INCLUDEDIR)|' \
		$< >$@

install: all $(OUT)/rkhdrvivid.pc
	install -Dm644 rkhdrvivid.h $(DESTDIR)$(INCLUDEDIR)/rkhdrvivid.h
	install -Dm644 $(LIB) $(DESTDIR)$(LIBDIR)/librkhdrvivid.a
	install -Dm644 $(OUT)/rkhdrvivid.pc $(DESTDIR)$(LIBDIR)/pkgconfig/rkhdrvivid.pc
	install -Dm755 $(TOOLS) $(DESTDIR)$(BINDIR)/rkhdrvivid-image

$(OUT)/units: test/units.c rkhdrvivid.c rkhdrvivid.h tables.h | $(OUT)
	$(CC) $(CFLAGS) -o $@ $< -ldl -lm

$(OUT)/end_to_end: test/end_to_end.c rkhdrvivid.c rkhdrvivid.h tables.h test/sei_writer.h | $(OUT)
	$(CC) $(CFLAGS) -rdynamic -o $@ $< -ldl -lm

$(OUT)/loadable: test/loadable.c | $(OUT)
	$(CC) $(CFLAGS) -o $@ $<

# bionic's libc, libm and libdl, as the stock library links them, over glibc
$(OUT)/libc.so: test/shim/libc.c test/shim/version.map | $(OUT)
	$(CC) $(SHIM_FLAGS) -Wl,-soname,libc.so -o $@ $<

$(OUT)/libm.so: test/shim/libm.c test/shim/version.map | $(OUT)
	$(CC) $(SHIM_FLAGS) -Wl,-soname,libm.so -o $@ $< -lm

$(OUT)/libdl.so: | $(OUT)
	$(CC) -O2 -shared -fPIC -Wl,-soname,libdl.so -o $@ -x c /dev/null

clean:
	rm -rf $(OUT)

REMOTE = /var/tmp/rkhdrvivid
SSH_OPTS = -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR

# on the target: the stock library made loadable in place, then both tests
check:
	@test -n "$(TARGET)" -a -f "$(STOCK)" || \
		{ echo "usage: make check TARGET=<user@host> STOCK=<libhdr_params_parser.so>"; exit 2; }
	ssh $(SSH_OPTS) $(TARGET) mkdir -p $(REMOTE)
	scp -q $(SSH_OPTS) $(TESTS) $(STOCK) $(TARGET):$(REMOTE)/
	ssh $(SSH_OPTS) $(TARGET) 'cd $(REMOTE) && \
		./loadable libhdr_params_parser.so libhdr_params_parser.so && \
		LD_LIBRARY_PATH=. ./units && LD_LIBRARY_PATH=. ./end_to_end; \
		status=$$?; rm -rf $(REMOTE); exit $$status'

.PHONY: all example tests install check clean
