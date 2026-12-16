set -e
cd /w
# in an arm64 Debian container: libwayland-dev wayland-protocols gcc; the screencopy XML from wlroots 0.18.2
P=/usr/share/wayland-protocols/unstable/linux-dmabuf/linux-dmabuf-unstable-v1.xml
wayland-scanner client-header $P linux-dmabuf-v1-client.h
wayland-scanner private-code $P linux-dmabuf-v1.c
wayland-scanner client-header wlr-screencopy-unstable-v1.xml wlr-screencopy-unstable-v1-client.h
wayland-scanner private-code wlr-screencopy-unstable-v1.xml wlr-screencopy-unstable-v1.c
gcc -O2 -Wall -Wextra -I. wbcopy.c linux-dmabuf-v1.c wlr-screencopy-unstable-v1.c -lwayland-client -o wbcopy
file wbcopy
