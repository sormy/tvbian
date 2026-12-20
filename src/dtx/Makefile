# dtx on the host: the library, its command and its unit tests, built into OUT. libfdt from
# pkg-config, or LIBFDT_CFLAGS and LIBFDT_LIBS.

OUT ?= .
LIBFDT_CFLAGS ?= $(shell pkg-config --cflags libfdt 2>/dev/null || echo -I/opt/homebrew/include)
LIBFDT_LIBS ?= $(shell pkg-config --libs libfdt 2>/dev/null || echo -L/opt/homebrew/lib -lfdt)
CFLAGS ?= -O2 -g
override CFLAGS += -std=c11 -Wall -Wextra -Werror -D_DEFAULT_SOURCE -I. $(LIBFDT_CFLAGS)
LIBRARY := $(addprefix $(OUT)/,tree.o rules.o refs.o translate.o props.o finish.o convert.o \
	defaults.o report.o disk.o stock.o vendor.o stock_facts.o sys_config.o api.o)
TESTS := $(addprefix $(OUT)/tests/,test_rules test_tree test_stock test_facts test_backups)

all: $(OUT)/dtx

$(OUT)/dtx: $(OUT)/main.o $(LIBRARY)
	$(CC) $(CFLAGS) -o $@ $^ $(LIBFDT_LIBS) -lz

$(OUT)/tests/%: tests/%.c tests/check.h $(LIBRARY)
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -o $@ $< $(LIBRARY) $(LIBFDT_LIBS) -lz

test: $(TESTS)
	@for t in $(TESTS); do $$t || exit 1; done

$(OUT)/%.o: %.c *.h
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -c -o $@ $<

clean:
	rm -f $(OUT)/dtx $(OUT)/*.o $(TESTS)

.PHONY: all test clean
