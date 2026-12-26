# The VA-API driver, every backend in one, its probe and its checks. OUT is where they go.
#   make                    tvb_drv_video.so and va_probe
#   make unit               the unit tests and the rebuilds' replay, under the sanitizers
#   make clips              the test clips: FFmpeg's test pattern encoded, FATE samples fetched
#   make check              the unit tests, the suite's own, then the driver on the CPU test
#                           engine behind Xvfb
#   make install DESTDIR=<root> PREFIX=<prefix> LIBDIR=<libdir>
#                           the driver under each GPU's name, the probe, the udev rule, and
#                           the clients' settings in clients/
VERSION = 0.1
OUT ?= build
PREFIX ?= /usr/local
LIBDIR ?= $(PREFIX)/lib
DRIDIR ?= $(LIBDIR)/dri
LIBEXECDIR ?= $(PREFIX)/libexec/tvb-va-driver
UDEVDIR ?= $(PREFIX)/lib/udev/rules.d
SYSCONFDIR ?= /etc
GENERATOR ?= $(PREFIX)/lib/systemd/user-environment-generators/60-tvb-va-driver
PROFILEDIR ?= $(SYSCONFDIR)/profile.d
CHROMIUMDIR ?= $(SYSCONFDIR)/chromium.d
FIREFOXDIR ?= $(PREFIX)/lib/firefox-esr/defaults/pref
MPVDIR ?= $(SYSCONFDIR)/mpv
SUNSHINEDIR ?= $(PREFIX)/lib/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d
CFLAGS ?= -O2
CFLAGS += -std=gnu11 -Wall -Wextra -Wno-unused-parameter -Werror
PKG_CONFIG ?= pkg-config

# libva names a driver after the DRM driver of the node a client opens: the GPUs it may open, and
# the displays, a client on GBM opening the display's primary node where it has no render node
GPU_DRIVERS = lima panfrost panthor etnaviv v3d msm
DISPLAY_DRIVERS = rockchip sun4i-drm meson
FRONT_END = driver picture surface pixels encode vpp bitstream settings drawn gpu memory h264 hevc \
	vp8 vp9 mpeg2 jpeg mpeg4 vc1
REQUEST = backend_request request_h264 request_hevc request_vp8 request_vp9 vp9_header \
	request_mpeg2 request_mpeg4 request_vc1
V4L2M2M = backend_v4l2m2m v4l2
sources = $(patsubst %,src/%.c,$(1))
HEADERS = $(wildcard src/*.h)

VA = libva libdrm gbm
# nothing exported but the init symbol; MPP's own symbols stay inside
SHARED = -fPIC -shared -fvisibility=hidden -Wl,--exclude-libs,ALL -Wl,-Bsymbolic \
	-Wl,--no-undefined -Wl,-z,defs
DRIVER_SOURCES = $(call sources,$(FRONT_END) backend backend_mpp rga $(REQUEST) $(V4L2M2M))
# the CPU test engine: FFmpeg's decoders, the Cedrus backend writing its controls out
HOST_SOURCES = $(call sources,$(FRONT_END) backend backend_lavc $(REQUEST) $(V4L2M2M))
UNIT_TESTS = $(patsubst tests/unit/%.c,$(OUT)/host/unit/%,$(wildcard tests/unit/test_*.c)) \
	$(OUT)/host/unit/replay
SANITIZE = -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

all: $(OUT)/tvb_drv_video.so $(OUT)/va_probe

$(OUT)/tvb_drv_video.so: $(DRIVER_SOURCES) $(HEADERS)
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -DHAVE_MPP=1 -DHAVE_REQUEST=1 -DHAVE_V4L2M2M=1 \
		$(shell $(PKG_CONFIG) --cflags $(VA) rockchip_mpp) $(SHARED) $(LDFLAGS) -o $@ \
		$(DRIVER_SOURCES) $(shell $(PKG_CONFIG) --libs $(VA) rockchip_mpp) -lstdc++ -lm -lpthread

$(OUT)/va_probe $(OUT)/host/va_probe: tools/va_probe.c
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< \
		$(shell $(PKG_CONFIG) --cflags --libs libva libva-drm libdrm) -ldl

$(OUT)/host/tvb_drv_video.so: $(HOST_SOURCES) $(HEADERS)
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -DHAVE_LAVC=1 -DHAVE_REQUEST=1 \
		$(shell $(PKG_CONFIG) --cflags $(VA) libavcodec libavutil) $(SHARED) $(LDFLAGS) -o $@ \
		$(HOST_SOURCES) $(shell $(PKG_CONFIG) --libs $(VA) libavcodec libavutil) -lm -lpthread

$(OUT)/host/unit/%: tests/unit/%.c $(call sources,$(FRONT_END) vp9_header) tests/unit/no_backend.c \
		$(HEADERS)
	mkdir -p $(@D)
	$(CC) $(CFLAGS) $(SANITIZE) $(shell $(PKG_CONFIG) --cflags $(VA)) -o $@ $< \
		$(call sources,$(FRONT_END) vp9_header) tests/unit/no_backend.c \
		$(shell $(PKG_CONFIG) --libs $(VA)) -lm -lpthread

# the v4l2m2m backend's own test: it includes the backend's source, the device behind it is a
# wrapped ioctl, so the v4l2 sources join and no backend is linked
$(OUT)/host/unit/test_v4l2m2m_maps: tests/unit/test_v4l2m2m_maps.c \
		$(call sources,$(FRONT_END) vp9_header) src/v4l2.c tests/unit/no_backend.c $(HEADERS)
	mkdir -p $(@D)
	$(CC) $(CFLAGS) $(SANITIZE) -Wl,--wrap=ioctl $(shell $(PKG_CONFIG) --cflags $(VA)) -o $@ $< \
		$(call sources,$(FRONT_END) vp9_header) src/v4l2.c tests/unit/no_backend.c \
		$(shell $(PKG_CONFIG) --libs $(VA)) -lm -lpthread

unit: $(UNIT_TESTS)

clips:
	python3 tests/vaapi_test.py clips --out $(OUT)/clips

# the unit suite's failure is reported after the host suite has run too
check: unit $(OUT)/host/tvb_drv_video.so $(OUT)/host/va_probe
	python3 -m unittest discover -s tests
	python3 tests/vaapi_test.py unit --driver-dir $(OUT)/host --clips $(OUT)/clips; \
	unit=$$?; python3 tests/vaapi_test.py host --driver-dir $(OUT)/host --clips $(OUT)/clips && \
	exit $$unit

$(OUT)/environment.sh: clients/environment.sh
	mkdir -p $(@D)
	sed 's|@GENERATOR@|$(GENERATOR)|' $< >$@

$(OUT)/70-tvb-va-driver.rules:
	mkdir -p $(@D)
	{ for gpu in $(GPU_DRIVERS); do \
		echo "SUBSYSTEM==\"drm\", KERNEL==\"renderD*\", DRIVERS==\"$$gpu\", SYMLINK+=\"dri/va\""; \
	done; \
	echo 'SUBSYSTEM=="dma_heap", KERNEL=="system|default_cma_region", GROUP="video", MODE="0660"'; } >$@

# /dev/dri/va: the GPU's render node, for a program that opens only the node it is named, as
# Chromium does; the heaps for the video group: a surface's memory, exported to the compositor
install: all $(OUT)/70-tvb-va-driver.rules $(OUT)/environment.sh
	install -Dm644 $(OUT)/tvb_drv_video.so $(DESTDIR)$(DRIDIR)/tvb_drv_video.so
	for gpu in $(GPU_DRIVERS) $(DISPLAY_DRIVERS); do ln -sf tvb_drv_video.so $(DESTDIR)$(DRIDIR)/$${gpu}_drv_video.so; done
	install -Dm755 $(OUT)/va_probe $(DESTDIR)$(LIBEXECDIR)/va_probe
	install -Dm644 $(OUT)/70-tvb-va-driver.rules $(DESTDIR)$(UDEVDIR)/70-tvb-va-driver.rules
	install -Dm755 clients/environment-generator $(DESTDIR)$(GENERATOR)
	install -Dm644 $(OUT)/environment.sh $(DESTDIR)$(PROFILEDIR)/tvb-va-driver.sh
	install -Dm644 clients/chromium $(DESTDIR)$(CHROMIUMDIR)/tvb-va-driver
	install -Dm644 clients/firefox.js $(DESTDIR)$(FIREFOXDIR)/tvb-va-driver.js
	install -Dm644 clients/mpv.conf $(DESTDIR)$(MPVDIR)/mpv.conf
	install -Dm644 clients/sunshine.conf $(DESTDIR)$(SUNSHINEDIR)/tvb-va-driver.conf

clean:
	rm -rf $(OUT)

.PHONY: all unit clips check install clean
