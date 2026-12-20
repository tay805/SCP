#include <stdio.h>
#include <stdlib.h>
int main(void) { /* glibc reference for default seed 1: 1804289383 846930886 1681692777 1714636915 1957747793 */
  long want[5] = {1804289383, 846930886, 1681692777, 1714636915, 1957747793}; int ok = 1;
  for (int i = 0; i < 5; i++) { int v = rand(); printf("%d ", v); ok &= v == want[i]; }
  srand(1); int a = rand(); ok &= a == 1804289383; /* srand(1) resets to the default sequence */
  printf("\nseed 1 self-check: %s\n", ok ? "PASS" : "FAIL"); return !ok; }
