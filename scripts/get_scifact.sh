#!/usr/bin/env bash
# Download SciFact (Wadden et al., 2020; CC BY-NC 2.0) into ./data/scifact
set -euo pipefail
mkdir -p data/scifact && cd data/scifact
curl -sL -o data.tar.gz https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz
tar xzf data.tar.gz && rm data.tar.gz
echo "SciFact ready in data/scifact/data"
