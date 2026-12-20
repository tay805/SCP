/* MATCHED (Amendment 2): glibc-compatible rand()/srand() (glibc random_r.c, TYPE_3: x^31 + x^3 + 1, degree 31, separation 3),
   default state as after srand(1). Linked into the solver binary so that its calls to rand() use this generator
   instead of macOS libc's. Written from the published algorithm; no change to codm_star sources. Not thread-safe (their solver is single-threaded). */
#include <stdint.h>
static int32_t r[34]; static int f, b, inited = 0;
void srand(unsigned int seed) {
  int i; int32_t word;
  if (seed == 0) seed = 1;
  r[0] = (int32_t)seed;
  for (i = 1; i < 31; i++) {
    /* r[i] = (16807 * r[i-1]) % 2147483647, computed as in glibc without overflow */
    long hi = r[i - 1] / 127773, lo = r[i - 1] % 127773;
    word = (int32_t)(16807 * lo - 2836 * hi);
    if (word < 0) word += 2147483647;
    r[i] = word;
  }
  f = 3; b = 0; /* front and rear pointers into the 31-word table: fptr = &state[SEP], rptr = &state[0] */
  inited = 1;
  /* discard 310 outputs (10 * degree) as glibc does */
  for (i = 0; i < 310; i++) {
    r[f] = (int32_t)((uint32_t)r[f] + (uint32_t)r[b]);
    if (++f >= 31) { f = 0; ++b; } else if (++b >= 31) b = 0;
  }
}
int rand(void) {
  uint32_t v; int32_t res;
  if (!inited) srand(1);
  v = (uint32_t)r[f] + (uint32_t)r[b];
  r[f] = (int32_t)v; res = (int32_t)(v >> 1);
  if (++f >= 31) { f = 0; ++b; } else if (++b >= 31) b = 0;
  return res;
}
