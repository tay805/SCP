#include <stdio.h>
#include <stdlib.h>
int main(void) { /* glibc seed-1 outputs 1-10 (values 6-10 from common glibc reference listings) */
  long want[10] = {1804289383, 846930886, 1681692777, 1714636915, 1957747793, 424238335, 719885386, 1649760492, 596516649, 1189641421}; int ok = 1;
  for (int i = 0; i < 10; i++) { int v = rand(); printf("%d ", v); ok &= v == want[i]; }
  printf("\nfirst 10 self-check: %s\n", ok ? "PASS" : "FAIL"); return !ok; }
