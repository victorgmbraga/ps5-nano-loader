// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * Freestanding PIC hooks mapped into SceShellUI.
 *
 * Wraps Sce.Vsh.Accessor.Db BuildWhereClause methods to filter out the active
 * shortcut's Title ID in RAM using mono_string_new (which safely participates
 * in Mono's cooperative GC), and invokes ReactApplicationSceneManager.ReloadApp
 * for NPXS40002 (HomeUI).
 */
#include "shellui_hide_shared.h"

__attribute__((section(".shared"), aligned(64), visibility("hidden")))
struct wkal_sh_shared g_wkal_sh_shared;
extern void *g_wkal_sh_tramp_app(void *self, void *bind_values) __attribute__((visibility("hidden")));
extern void *g_wkal_sh_tramp_con(void *self, void *bind_values) __attribute__((visibility("hidden")));
extern void *g_wkal_sh_tramp_mix(void *self) __attribute__((visibility("hidden")));

static void *wkal_sh_filter_where(void *orig, const char *col_expr,
                                  volatile uint32_t *filtered_cnt) {
  if (!g_wkal_sh_shared.active) {
    return orig;
  }

  void *(*get_dom)(void) =
      (void *(*)(void))(uintptr_t)g_wkal_sh_shared.mono_get_root_domain;
  void *(*str_new)(void *, const char *) =
      (void *(*)(void *, const char *))(uintptr_t)g_wkal_sh_shared.mono_string_new;
  int32_t (*str_len)(void *) =
      (int32_t (*)(void *))(uintptr_t)g_wkal_sh_shared.mono_string_length;
  const uint16_t *(*str_chars)(void *) =
      (const uint16_t *(*)(void *))(uintptr_t)g_wkal_sh_shared.mono_string_chars;

  if (!get_dom || !str_new || !str_len || !str_chars) {
    return orig;
  }

  void *dom = get_dom();
  if (!dom) {
    return orig;
  }

  int orig_len = 0;
  const uint16_t *chars = (const uint16_t *)0;
  if (orig) {
    orig_len = str_len(orig);
    chars = str_chars(orig);
  }

  char out[2048];
  int out_len = wkal_sh_rewrite_where_u16(chars, orig_len, col_expr,
                                          g_wkal_sh_shared.title_id,
                                          out, (int)sizeof(out));
  if (out_len <= 0) {
    return orig;
  }

  void *res = str_new(dom, out);
  if (!res) {
    return orig;
  }

  __atomic_fetch_add(filtered_cnt, 1, __ATOMIC_RELAXED);
  return res;
}

void *wkal_sh_hook_app(void *self, void *bind_values) {
  void *orig = g_wkal_sh_tramp_app(self, bind_values);
  __atomic_fetch_add(&g_wkal_sh_shared.calls_app, 1, __ATOMIC_RELAXED);
  return wkal_sh_filter_where(orig, "icon.titleId",
                              &g_wkal_sh_shared.filtered_app);
}

void *wkal_sh_hook_con(void *self, void *bind_values) {
  void *orig = g_wkal_sh_tramp_con(self, bind_values);
  __atomic_fetch_add(&g_wkal_sh_shared.calls_con, 1, __ATOMIC_RELAXED);
  return wkal_sh_filter_where(orig, "cicon.primaryTitleId",
                              &g_wkal_sh_shared.filtered_con);
}

void *wkal_sh_hook_mix(void *self) {
  void *orig = g_wkal_sh_tramp_mix(self);
  __atomic_fetch_add(&g_wkal_sh_shared.calls_mix, 1, __ATOMIC_RELAXED);
  return wkal_sh_filter_where(orig, "grp.itemId",
                              &g_wkal_sh_shared.filtered_mix);
}

int wkal_sh_do_reload(void *unused) {
  (void)unused;
  void *(*get_dom)(void) =
      (void *(*)(void))(uintptr_t)g_wkal_sh_shared.mono_get_root_domain;
  void *(*thr_attach)(void *) =
      (void *(*)(void *))(uintptr_t)g_wkal_sh_shared.mono_thread_attach;
  void *(*str_new)(void *, const char *) =
      (void *(*)(void *, const char *))(uintptr_t)g_wkal_sh_shared.mono_string_new;
  void (*reload_app)(void *) =
      (void (*)(void *))(uintptr_t)g_wkal_sh_shared.fn_reload_app;

  if (!get_dom || !thr_attach || !str_new || !reload_app) {
    return -1;
  }
  void *dom = get_dom();
  if (!dom) {
    return -2;
  }
  thr_attach(dom);
  void *tid = str_new(dom, "NPXS40002");
  if (!tid) {
    return -3;
  }
  reload_app(tid);
  __atomic_fetch_add(&g_wkal_sh_shared.reload_count, 1, __ATOMIC_RELAXED);
  return 0;
}
