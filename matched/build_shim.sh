#!/bin/sh
# MATCHED Amendment 2 (i): same as build_O2_patched plus rand_shim/glibc_rand.c (glibc-compatible rand/srand) in the link. No change to their sources.
set -e
T=${SCP_ROOT:?set SCP_ROOT to the root of this repository}/third_party; C=$T/codm_star; BO=$T/boost_1_86_0/boost-1.86.0
M=$SCP_ROOT/matched
export TMPDIR=${TMPDIR:-/tmp}
INC="-I$C/include -I$C/include/cca_star -I$C/include/codm_star -I$C/subprojects/rapidxml/include -I$BO"
SRC="$C/src/graph.cpp $C/src/instance_loader.cpp $C/src/codm_star/codm_star.cpp $C/src/codm_star/subplanners_manager.cpp $C/src/cca_star/cca_star.cpp"
PO=$(ls $BO/libs/program_options/src/*.cpp | grep -v winmain)
mkdir -p $M/build_O2_patched_glibcrand
clang -O2 -c -o $M/build_O2_patched_glibcrand/glibc_rand.o $M/rand_shim/glibc_rand.c
echo "== build_O2_patched_glibcrand: clang++ -std=c++17 -O2 + glibc_rand.o"
clang++ -std=c++17 -O2 -w $INC -o $M/build_O2_patched_glibcrand/rcmapf_solver $M/src_patched/main.cpp $SRC $PO $M/build_O2_patched_glibcrand/glibc_rand.o
shasum -a 256 $M/build_O2_patched_glibcrand/rcmapf_solver
echo "rand symbols:"; nm -m $M/build_O2_patched_glibcrand/rcmapf_solver | grep -E " _s?rand$"
echo "orig build rand symbols:"; nm -m $M/build_O2_patched/rcmapf_solver | grep -E " _s?rand$"
