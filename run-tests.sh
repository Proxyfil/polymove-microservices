#!/bin/bash

# Quick test runner - convenience wrapper
# This script is a shortcut to run the tests from the root directory

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "$SCRIPT_DIR/tests/run-all-tests.sh" "$@"
