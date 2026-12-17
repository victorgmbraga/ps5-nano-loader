/*
 * Disposable helper process spawned by bootstrap.c after launching the
 * embedded payload. Waits briefly for kexp/Wobkot to return cleanly inside
 * SceNKWebProcess, then navigates back to the PS5 home screen so the OS
 * closes the browser without an error popup.
 */

#include <unistd.h>

#include "browser_close.h"

int main(void) {
  usleep(300000);
  return wkal_close_browser() == 0 ? 0 : 1;
}
