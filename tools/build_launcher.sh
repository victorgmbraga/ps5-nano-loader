#!/usr/bin/env bash
# Build a one-shot embedded payload launcher from the pinned ps5-elfldr sources
# using the active build profile (PROFILE, default: kstuff-ng).
# No socksrv/listener is built: bootstrap.c spawns the embedded payload ELF.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SDK="${PS5_PAYLOAD_SDK:-/opt/ps5-payload-sdk}"
CC="$SDK/bin/prospero-clang"
LOADER="$ROOT/third_party/ps5-elfldr"

eval "$(python3 "$ROOT/tools/profile_config.py" --sync-header --shell)"

PAYLOAD="$PROFILE_PAYLOAD_DEST"
OUT="$PROFILE_LAUNCHER_BIN"
WORK="$PROFILE_LAUNCHER_WORK"

if [ ! -x "$CC" ]; then
    echo "Error: PS5 SDK not found at $SDK (set PS5_PAYLOAD_SDK)." >&2
    exit 1
fi
if [ ! -s "$PAYLOAD" ]; then
    echo "Error: $PAYLOAD is missing; run ./tools/download_deps.sh first." >&2
    exit 1
fi
if [ ! -f "$LOADER/elfldr.c" ]; then
    echo "Error: ps5-elfldr submodule is not initialised." >&2
    exit 1
fi

rm -rf "$WORK"
mkdir -p "$WORK" "$(dirname "$OUT")"
cp "$LOADER"/*.c "$LOADER"/*.h "$WORK"/
cp "$ROOT/launcher/bootstrap.c" "$WORK/bootstrap.c"
cp "$ROOT/launcher/close_browser.c" "$WORK/close_browser.c"
cp "$ROOT/src/browser_close.c" "$WORK/browser_close.c"
cp "$ROOT/include/browser_close.h" "$WORK/browser_close.h"
cp "$ROOT/include/wkali_profile.h" "$WORK/wkali_profile.h"
cp "$PAYLOAD" "$WORK/payload.elf"

cat > "$WORK/Makefile" <<'EOF'
PS5_PAYLOAD_SDK ?= /opt/ps5-payload-sdk
include $(PS5_PAYLOAD_SDK)/toolchain/prospero.mk

CFLAGS += -Wall -Werror -O1

all: launcher.elf

close_browser.o: close_browser.c browser_close.h
	$(CC) $(CFLAGS) -c -o $@ close_browser.c
browser_close.o: browser_close.c browser_close.h
	$(CC) $(CFLAGS) -c -o $@ browser_close.c
close-browser.elf: close_browser.o browser_close.o
	$(CC) -o $@ $^ -lSceUserService
	$(STRIP) $@

bootstrap.o: bootstrap.c wkali_profile.h payload.elf close-browser.elf
	$(CC) $(CFLAGS) -c -o $@ bootstrap.c
main.o: main.c bootstrap.elf
	$(CC) $(CFLAGS) -c -o $@ main.c
elfldr.o: elfldr.c
	$(CC) $(CFLAGS) -c -o $@ elfldr.c
pt.o: pt.c
	$(CC) $(CFLAGS) -c -o $@ pt.c
notify.o: notify.c
	$(CC) $(CFLAGS) -c -o $@ notify.c

bootstrap.elf: bootstrap.o elfldr.o pt.o notify.o
	$(CC) -o $@ $^
	$(STRIP) $@

launcher.elf: main.o elfldr.o pt.o notify.o
	$(CC) -o $@ $^
	$(STRIP) $@

clean:
	rm -f *.o *.elf
EOF

make -C "$WORK" -j"$(nproc)" launcher.elf
cp "$WORK/launcher.elf" "$OUT"
echo "Built $OUT (profile: $PROFILE_ID, payload: $PROFILE_PAYLOAD_NAME)"
