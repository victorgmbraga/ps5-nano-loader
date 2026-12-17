# Native installer for offline PS5 WebKit shortcut apps.
PYTHON := python3
LOADER ?= $(if $(wildcard third_party/ps5-webkit-remote-loader/installer/common/common.mk),third_party/ps5-webkit-remote-loader,../..)
INSTALLER_COMMON := $(LOADER)/installer/common
include $(INSTALLER_COMMON)/common.mk
SDK ?= $(or $(PS5_PAYLOAD_SDK),/opt/ps5-payload-sdk)
CC := $(SDK)/bin/prospero-clang
STRIP := $(SDK)/bin/prospero-strip
TARGET := $(SDK)/target
CFLAGS := -Os -Wall -ffunction-sections -fdata-sections -Iinclude -I$(INSTALLER_COMMON) -I$(TARGET)/include
LDFLAGS := -Wl,--gc-sections
LIBS := $(TARGET)/lib/libmicrohttpd.a -L$(TARGET)/lib -lpthread \
        -lSceNetCtl -lSceUserService -lSceSystemService -lSceAppInstUtil
# The shared installer helper follows symlinks while clearing WebKit data;
# use the hardened product-specific cleaner instead.
COMMON_SRCS := $(filter-out $(INSTALLER_COMMON)/webkit_cleaner.c,$(INSTALLER_COMMON_SRCS))
SRCS := src/main.c src/http_server.c src/http_policy.c src/webkit_cleaner.c $(COMMON_SRCS)
ELF := installer.elf

# Active build profile (profiles/<name>.json or path to a JSON profile).
PROFILE ?= kstuff-ng
export PROFILE
PROFILE_HEADER := include/wkali_profile.h

ifneq ($(filter-out clean,$(MAKECMDGOALS))$(if $(MAKECMDGOALS),,all),)
PROFILE_ID := $(shell $(PYTHON) tools/profile_config.py --sync-header --get id)
ifeq ($(PROFILE_ID),)
$(error Invalid or unknown PROFILE '$(PROFILE)'. Check profiles/*.json)
endif
PROFILE_FILE := $(shell $(PYTHON) tools/profile_config.py --get source_path)
PROFILE_ICON := $(shell $(PYTHON) tools/profile_config.py --get icon_path)
PAYLOAD_BIN := $(shell $(PYTHON) tools/profile_config.py --get payload_dest)
PAYLOAD_LAUNCHER := $(shell $(PYTHON) tools/profile_config.py --get launcher_bin)
PAYLOAD_LAUNCHER_NAME := $(shell $(PYTHON) tools/profile_config.py --get launcher_name)
else
PROFILE_ID := $(shell $(PYTHON) tools/profile_config.py --get id 2>/dev/null)
PROFILE_FILE := $(shell $(PYTHON) tools/profile_config.py --get source_path 2>/dev/null)
PROFILE_ICON := $(shell $(PYTHON) tools/profile_config.py --get icon_path 2>/dev/null)
PAYLOAD_BIN := $(shell $(PYTHON) tools/profile_config.py --get payload_dest 2>/dev/null)
PAYLOAD_LAUNCHER := $(shell $(PYTHON) tools/profile_config.py --get launcher_bin 2>/dev/null)
PAYLOAD_LAUNCHER_NAME := $(shell $(PYTHON) tools/profile_config.py --get launcher_name 2>/dev/null)
endif

# One version per make invocation, including dirty-tree builds.
ifndef BUILD_VERSION
BUILD_VERSION := $(shell $(PYTHON) tools/gen_version.py --print)
endif
export BUILD_VERSION

APP_PAGE := build/autoloader/index.html
STAGE := frontend/dist
REGISTRY := include/file_registry.h include/file_registry.c
ICONS := assets/icon0.png
INSTALLER_LOGO := frontend/installer-page/logo.svg

# Optional cache-repair hardware test builds; use make clean all when changing.
SIMULATE ?= 0
ifneq ($(SIMULATE),0)
CFLAGS += -DINSTALLER_SIMULATE_CACHE_CORRUPTION=$(SIMULATE)
endif

all: $(ELF)

profile:
	$(PYTHON) tools/profile_config.py --sync-header --json

version:
	$(PYTHON) tools/gen_version.py

print-version:
	@echo $(BUILD_VERSION)

test:
	$(PYTHON) tools/test_profiles.py
	$(PYTHON) tools/test_modular_build.py
	$(PYTHON) tools/test_http_policy.py
	$(PYTHON) tools/test_webkit_cleaner.py
	node tools/test_installer.js
	node tools/test_selection_flow.js

# Run on Linux or in the SDK container; PS5 services are stubbed.
test-native:
	$(PYTHON) $(LOADER)/tools/installer_common_test.py

icons: $(ICONS) $(INSTALLER_LOGO)
assets/icon0.png: $(PROFILE_ICON) $(PROFILE_HEADER) tools/gen_icons.py
	$(PYTHON) tools/gen_icons.py

$(INSTALLER_LOGO): $(PROFILE_ICON) $(PROFILE_HEADER)
	@case "$(PROFILE_ICON)" in \
	  *.svg) cp "$(PROFILE_ICON)" $@ ;; \
	  *) cp assets/icon.svg $@ ;; \
	esac

payload-deps:
	./tools/download_deps.sh

$(PAYLOAD_BIN): $(PROFILE_FILE) tools/download_deps.sh
	./tools/download_deps.sh
	@test -s $@

$(PAYLOAD_LAUNCHER): $(PAYLOAD_BIN) $(PROFILE_HEADER) launcher/bootstrap.c tools/build_launcher.sh $(wildcard third_party/ps5-elfldr/*.c third_party/ps5-elfldr/*.h)
	./tools/build_launcher.sh

# Homescreen page: the profile's payload is embedded in the one-shot launcher,
# so there is no target payload socket and no runtime listener.
page: $(PAYLOAD_LAUNCHER) $(PROFILE_HEADER)
	@mkdir -p build/autoloader
	$(PYTHON) tools/build_modular_page.py \
	    --output-dir build/autoloader \
	    --loader-dir $(LOADER) \
	    --version $(BUILD_VERSION) \
	    --elfldr-name $(PAYLOAD_LAUNCHER_NAME) \
	    --elfldr-bin $(PAYLOAD_LAUNCHER)

registry: version page $(INSTALLER_LOGO)
	rm -rf $(STAGE)
	@mkdir -p $(STAGE)/app/$(BUILD_VERSION)
	cp frontend/installer-page/index.html $(INSTALLER_LOGO) $(STAGE)/
	cp frontend/pointer/index.html $(STAGE)/app/index.html
	cp -R build/autoloader/. $(STAGE)/app/$(BUILD_VERSION)/
	$(PYTHON) tools/gen_file_registry.py $(STAGE) $(word 1,$(REGISTRY)) $(word 2,$(REGISTRY))

$(ELF): registry icons $(SRCS) $(wildcard include/*.h) $(wildcard src/*.h) $(INSTALLER_COMMON_HEADERS)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(SRCS) include/file_registry.c $(LIBS)
	$(STRIP) $@

dev: page
	$(PYTHON) -m http.server 8123 --bind 127.0.0.1 --directory build/autoloader

clean:
	rm -rf $(STAGE) build/autoloader build/launcher
	rm -f $(ELF) $(REGISTRY) include/wkali_version.h $(PROFILE_HEADER) \
	      assets/param.json $(ICONS) $(INSTALLER_LOGO) $(PAYLOAD_LAUNCHER)

.PHONY: all profile version print-version test test-native icons payload-deps page registry dev clean
