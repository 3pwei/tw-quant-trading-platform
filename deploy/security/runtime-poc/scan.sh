set -euo pipefail
out=$RUNNER_TEMP/evidence
export TRIVY_CACHE_DIR="$RUNNER_TEMP/poc-trivy"
trivy image --download-db-only
trivy --version | tee "$out/version"
db=$TRIVY_CACHE_DIR/db/trivy.db
sha256sum "$db" > "$out/database"
failed=0
for image in base-market base-worker min-market min-worker min-fixture; do
  opts=(--skip-db-update --offline-scan --scanners vuln --ignore-unfixed=false --image-src docker)
  sha256sum -c "$out/database"
  trivy image "${opts[@]}" --list-all-pkgs --format json -o "$out/$image.json" "$image"
  trivy image "${opts[@]}" --format cyclonedx -o "$out/$image.cdx" "$image"
  if ! trivy image "${opts[@]}" --severity HIGH,CRITICAL --exit-code 1 "$image"; then
    failed=1
  fi
done
sha256sum -c "$out/database"
python deploy/security/runtime-poc/compare.py "$out"
exit "$failed"
