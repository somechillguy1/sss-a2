/*
 * Copyright 2016 CSIRO
 *
 * This file is part of Mastik.
 *
 * Mastik is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * Mastik is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with Mastik.  If not, see <http://www.gnu.org/licenses/>.
 */

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <mastik/fr.h>
#include <mastik/util.h>
#include <unistd.h>

int main(int ac, char **av) {
  fr_t fr = fr_prepare();

  void *ptr = map_offset("FR-1-file-access.c", 0);
  fr_monitor(fr, ptr);
  ptr = map_offset("FR-2-file-access.c", 0);
  fr_monitor(fr, ptr);

  uint16_t res[2];
  fr_probe(fr, res);

  // threshold for 13900k
  // same core hit(victim on the SMT sibling): ~38 cycles
  // cross core hit(L3): ~174 cycles
  // miss: >220 cycles
  for (;;) {
    fr_probe(fr, res);
    if (res[0] < 100)
      printf("FR-1 accessed from same core (res0 = %4d)\n", res[0]);
    else if (res[0] < 200)
      printf("FR-1 accessed from other core (res0 = %4d)\n", res[0]);
    if (res[1] < 100)
      printf("FR-2 accessed from same core (res1 = %4d)\n", res[1]);
    else if (res[1] < 200)
      printf("FR-2 accessed from other core (res1 = %4d)\n", res[1]);
    delayloop(10000);
  }
}
