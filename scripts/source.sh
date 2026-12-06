#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p dist
tar --sort=name --mtime='2026-12-06 00:00:00Z' --owner=0 --group=0 --numeric-owner --exclude='./.git' --exclude='./dist' --exclude='./build' --exclude='./.cache' --exclude='__pycache__' --exclude='./.superpowers' -czf dist/pearos-source.tar.gz .
