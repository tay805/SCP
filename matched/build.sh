#!/bin/sh
# MATCHED builds of codm_star (ba95b94) by direct compilation (meson setup failed: no archiver found; see meson_setup_log.txt).
# Sources are read from third_party (unchanged); only main.cpp of the "patched" builds comes from src_patched/ (output-only patch).
set -e
T=${SCP_ROOT:?set SCP_ROOT to the root of this repository}/third_party; C=$T/codm_star; BO=$T/boost_1_86_0/boost-1.86.0
M=$SCP_ROOT/matched
export TMPDIR=${TMPDIR:-/tmp}
INC="-I$C/include -I$C/include/cca_star -I$C/include/codm_star -I$C/subprojects/rapidxml/include -I$BO"
SRC="$C/src/graph.cpp $C/src/instance_loader.cpp $C/src/codm_star/codm_star.cpp $C/src/codm_star/subplanners_manager.cpp $C/src/cca_star/cca_star.cpp"
PO=$(ls $BO/libs/program_options/src/*.cpp | grep -v winmain)
build() { # $1 dir, $2 flags, $3 main.cpp
  mkdir -p $M/$1; echo "== $1: clang++ -std=c++17 $2"
  clang++ -std=c++17 $2 -w $INC -o $M/$1/rcmapf_solver $3 $SRC $PO
  shasum -a 256 $M/$1/rcmapf_solver
}
build build_O2_patched "-O2" $M/src_patched/main.cpp      # main run
build build_O2_orig "-O2" $C/src/main.cpp                  # check: patch changes no length
build build_default_orig "-Og -g" $C/src/main.cpp          # meson defaults: optimization=g, debug=true (asserts on, as meson b_ndebug=false)
