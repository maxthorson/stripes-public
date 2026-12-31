#!/bin/bash
# Compile the game code with the Xcode that has the Metal toolchain.
set -euo pipefail
cd "$(dirname "$0")/MeowAstra"
if [[ -z "${DEVELOPER_DIR:-}" && -d /Applications/Xcode-beta.app/Contents/Developer ]]; then export DEVELOPER_DIR=/Applications/Xcode-beta.app/Contents/Developer; fi
"${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Build/BatchFiles/Mac/Build.sh" MeowAstraEditor Mac Development -project="$PWD/MeowAstra.uproject" -waitmutex 2>&1 | grep -E "error|warning:|Result"
