#include <stdint.h>
#include <mastik/util.h>

int main() {
  volatile char *p = map_offset("FR-2-file-access.c", 0);
  for (;;)
    (void)*p;
}
