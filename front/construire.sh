#!/bin/sh
# Reconstruit static/scene.js (three.js inclus) à partir de front/scene.js. Demande Node.js.
set -e
cd "$(dirname "$0")"
npm install --no-save three@0.180.0 esbuild@0.25.9
npx esbuild scene.js --bundle --minify --format=esm --legal-comments=inline --outfile=../static/scene.js
