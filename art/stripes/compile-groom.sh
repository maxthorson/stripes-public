#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
sdk="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Source/ThirdParty"
abc="$sdk/Alembic/Deploy/alembic-1.8.9"
math="$sdk/Imath/Deploy/Imath-3.2.2"
mkdir -p build/ue
clang++ -std=c++17 -O2 -I"$abc/include" -I"$math/include" -I"$math/include/Imath" \
    art/stripes/groom.cpp "$abc/Mac/lib/libAlembic.a" "$math/Mac/lib/libImath-3_2.a" \
    -o build/ue/write-groom
