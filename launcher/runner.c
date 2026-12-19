// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * Disposable launcher runner process spawned by bootstrap.c.
 *
 * Runs outside SceRedisServer so Redis never stalls while we:
 *   1. Close the PS5 WebKit browser cleanly via pshomeui:navigateToHome
 *      BEFORE starting the payload (reduces kernel memory pressure that can
 *      otherwise cause kstuff-ng's M_NOWAIT kmalloc at core_main.c:125 to fail).
 *   2. Apply the signature-based SceShellCore service-ID whitespace guard.
 *   3. Wait briefly for WebKit/kernel memory pressure to settle.
 *   4. Spawn the embedded payload (with a single automatic retry if kstuff.elf
 *      exits early during initial allocation).
 */

#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#if defined(__has_include)
#  if __has_include("wkali_profile.h")
#    include "wkali_profile.h"
#  endif
#endif

#ifndef WKAL_PAYLOAD_NAME
#define WKAL_PAYLOAD_NAME "kstuff-ng"
#endif

#ifndef WKAL_PAYLOAD_PROCESS_NAME
#define WKAL_PAYLOAD_PROCESS_NAME "kstuff.elf"
#endif

#ifndef WKAL_TITLE_ID
#define WKAL_TITLE_ID "WKKS00001"
#endif

#ifndef WKAL_PAYLOAD_DEDUP
#define WKAL_PAYLOAD_DEDUP 1
#endif

#ifndef WKAL_HIDE_AFTER_LAUNCH
#define WKAL_HIDE_AFTER_LAUNCH 0
#endif

#include "asset.h"
#include "browser_close.h"
#include "elfldr.h"
#include "log.h"
#include "shellcore_guard.h"
#if WKAL_HIDE_AFTER_LAUNCH
#include "shellui_hide.h"
#endif

INCASSET(payload_elf, "payload.elf");

static char* const payload_argv[] = {WKAL_PAYLOAD_PROCESS_NAME, 0};

static void wait_for_browser_settle(void) {
  /* Give SceNKWebProcess time to unload/suspend after navigating home so
   * kernel memory fragmentation from Wobkot/WebKit settles before heavy
   * payloads (especially kstuff-ng's 4 MiB M_NOWAIT pools at core_main.c:125).
   * Lightweight loaders like elfldr only need a brief pause. */
  const int is_lightweight =
      (strcmp(WKAL_PAYLOAD_PROCESS_NAME, "elfldr-boot.elf") == 0);
  const int max_polls = is_lightweight ? 5 : 25; /* 0.5 s vs up to 2.5 s */
  int browser_exited = 0;

  for (int i = 0; i < max_polls; i++) {
    if (elfldr_find_pid("SceNKWebProcess") <= 0) {
      browser_exited = 1;
      break;
    }
    usleep(100000);
  }

  if (browser_exited && !is_lightweight) {
    /* Let kernel finish reclaiming freed WebKit pages. */
    usleep(500000);
  }
}

int main(void) {
  pid_t mypid = getpid();

  if (elfldr_sanity_check(payload_elf, payload_elf_size)) {
    LOG_PUTS(WKAL_PAYLOAD_PROCESS_NAME " is corrupted");
    return 1;
  }

  if (elfldr_raise_privileges(mypid)) {
    LOG_PUTS("runner: unable to raise privileges");
    return 1;
  }

  /* Wait briefly for kexp/Wobkot inside SceNKWebProcess to finish cleanly,
   * then navigate back to the home screen FIRST. */
  usleep(300000);
  (void)wkal_close_browser();

  /* Apply SceShellCore RAM guard while the browser is tearing down. */
  (void)wkal_shellcore_guard_apply();

#if WKAL_PAYLOAD_DEDUP
  if (elfldr_find_pid(WKAL_PAYLOAD_PROCESS_NAME) > 0) {
    LOG_PUTS(WKAL_PAYLOAD_NAME " is already running");
#if WKAL_HIDE_AFTER_LAUNCH
    (void)wkal_shellui_hide_apply(WKAL_TITLE_ID);
#endif
    return 0;
  }
#endif

  wait_for_browser_settle();

  LOG_PUTS("Launching " WKAL_PAYLOAD_NAME "...");
  signal(SIGCHLD, SIG_IGN);
  pid_t child = elfldr_spawn(-1, payload_argv, payload_elf, payload_elf_size);
  if (child < 0) {
    LOG_PUTS("runner: failed to spawn " WKAL_PAYLOAD_NAME);
    return 1;
  }

  int payload_ok = 1;
#if WKAL_PAYLOAD_DEDUP
  /* kstuff-ng stays resident on success; if its M_NOWAIT kmalloc at
   * core_main.c:125 fails under transient memory pressure, it exits within
   * ~200 ms. Detect that early exit and retry once after a short settle. */
  if (strcmp(WKAL_PAYLOAD_PROCESS_NAME, "kstuff.elf") == 0) {
    usleep(1500000);
    if (kill(child, 0) != 0 && errno == ESRCH &&
        elfldr_find_pid(WKAL_PAYLOAD_PROCESS_NAME) <= 0) {
      LOG_PUTS("kstuff-ng exited early; retrying once after settle...");
      usleep(2000000);
      signal(SIGCHLD, SIG_IGN);
      child = elfldr_spawn(-1, payload_argv, payload_elf, payload_elf_size);
      if (child < 0) {
        LOG_PUTS("runner: retry spawn failed for " WKAL_PAYLOAD_NAME);
        return 1;
      }
      usleep(1500000);
      if (kill(child, 0) != 0 && errno == ESRCH &&
          elfldr_find_pid(WKAL_PAYLOAD_PROCESS_NAME) <= 0) {
        LOG_PUTS("kstuff-ng exited early again after retry");
        payload_ok = 0;
      }
    }
  }
#endif

#if WKAL_HIDE_AFTER_LAUNCH
  /* Hide the shortcut strictly in SceShellUI RAM only after the payload is
   * confirmed up, so a failed launch leaves the tile visible for retry. */
  if (payload_ok) {
    (void)wkal_shellui_hide_apply(WKAL_TITLE_ID);
  }
#else
  (void)payload_ok;
#endif

  return 0;
}
