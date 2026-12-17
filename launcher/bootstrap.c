/*
 * One-shot embedded payload launcher.
 *
 * Copyright (C) 2024 John Törnblom
 * Copyright (C) 2026 itsPLK
 *
 * This program is free software; you can redistribute it and/or modify it
 * under the terms of the GNU General Public License as published by the
 * Free Software Foundation; either version 3, or (at your option) any
 * later version.
 */

#include <signal.h>
#include <stdio.h>

#include <ps5/kernel.h>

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

#ifndef WKAL_PAYLOAD_DEDUP
#define WKAL_PAYLOAD_DEDUP 1
#endif

#include "asset.h"
#include "elfldr.h"
#include "log.h"
#include "pt.h"

INCASSET(payload_elf, "payload.elf");
INCASSET(close_browser_elf, "close-browser.elf");

static char* const argv[] = {WKAL_PAYLOAD_PROCESS_NAME, 0};
static char* const close_argv[] = {"wkal-close.elf", 0};

/**
 * Runs inside SceRedisServer. Spawns the embedded payload ELF in a fresh
 * process and returns, so kexp/Wobkot can finish normally. No listener.
 **/
int main(void) {
  pid_t mypid = getpid();
  uint8_t caps[16];
  uint64_t authid;
  intptr_t vnode;
  int ret;

  LOG_PUTS("Launching " WKAL_PAYLOAD_NAME "...");

  if(elfldr_sanity_check(payload_elf, payload_elf_size)) {
    LOG_PUTS(WKAL_PAYLOAD_PROCESS_NAME " is corrupted");
    return -1;
  }

  // backup my privileges
  if(!(vnode=kernel_get_proc_rootdir(mypid))) {
    LOG_PUTS("kernel_get_proc_rootdir failed");
    return -1;
  }
  if(kernel_get_ucred_caps(mypid, caps)) {
    LOG_PUTS("kernel_get_ucred_caps failed");
    return -1;
  }
  if(!(authid=kernel_get_ucred_authid(mypid))) {
    LOG_PUTS("kernel_get_ucred_authid failed");
    return -1;
  }

  if(elfldr_raise_privileges(mypid)) {
    LOG_PUTS("Unable to raise privileges");
    ret = -1;
#if WKAL_PAYLOAD_DEDUP
  } else if(elfldr_find_pid(WKAL_PAYLOAD_PROCESS_NAME) > 0) {
    // Check after raising privileges so KERN_PROC_ALL can see unjailed
    // processes outside SceRedisServer's jail.
    LOG_PUTS(WKAL_PAYLOAD_NAME " is already running");
    ret = 0;
#endif
  } else {
    signal(SIGCHLD, SIG_IGN);
    ret = elfldr_spawn(-1, argv, payload_elf, payload_elf_size);
  }

  if(ret >= 0 && elfldr_sanity_check(close_browser_elf, close_browser_elf_size) == 0) {
    signal(SIGCHLD, SIG_IGN);
    (void)elfldr_spawn(-1, close_argv, close_browser_elf, close_browser_elf_size);
  }

  // restore my privileges
  if(kernel_set_proc_jaildir(mypid, vnode)) {
    LOG_PUTS("kernel_set_proc_jaildir failed");
    ret = -1;
  }
  if(kernel_set_proc_rootdir(mypid, vnode)) {
    LOG_PUTS("kernel_set_proc_rootdir failed");
    ret = -1;
  }
  if(kernel_set_ucred_caps(mypid, caps)) {
    LOG_PUTS("kernel_set_ucred_caps failed");
    ret = -1;
  }
  if(kernel_set_ucred_authid(mypid, authid)) {
    LOG_PUTS("kernel_set_ucred_authid failed");
    ret = -1;
  }

  return ret < 0 ? -1 : 0;
}
