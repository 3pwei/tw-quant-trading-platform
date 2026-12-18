set -euo pipefail
d=deploy/security/runtime-poc
out=$RUNNER_TEMP/evidence
mkdir -p "$out"
export BUILDX_METADATA_PROVENANCE=max
url=https://deb.debian.org/debian/pool/main/s/sqlite3/libsqlite3-0_3.55.0-1_amd64.deb
curl --fail --silent --show-error --location --proto '=https' "$url" -o "$RUNNER_TEMP/poc-sqlite.deb"
echo "ffc824ffcf0031d997987da0fcca9991bf0e58b650e96f7f1625bef18d1ebfb0  $RUNNER_TEMP/poc-sqlite.deb" | sha256sum -c -
printf '%s\n' "$GITHUB_SHA" "$url" > "$out/source"
sha256sum "$RUNNER_TEMP/poc-sqlite.deb" >> "$out/source"
dpkg-deb -I "$RUNNER_TEMP/poc-sqlite.deb" >> "$out/source"
mkdir "$RUNNER_TEMP/public-source"
git archive HEAD | tar -x -C "$RUNNER_TEMP/public-source"
for role in market worker fixture; do
  args=()
  context=$RUNNER_TEMP/public-source
  if [[ $role == fixture ]]; then
    context=$RUNNER_TEMP/shioaji-source
    sed 's/^FROM .*/& AS source/' deploy/staging/Dockerfile.runtime > "$RUNNER_TEMP/recipe"
    args=(--secret "id=private_provider_wheel,src=$RUNNER_TEMP/capability-fixture.whl"
      --build-arg "PLATFORM_SOURCE_SHA=$GITHUB_SHA" --build-arg "PIPELINE_REVISION=$GITHUB_SHA"
      --build-arg CONFIGURATION_IDENTITY=poc --build-arg PRIVATE_PROVIDER_VERSION=0.0.0
      --build-arg CORE_WHEEL_SHA256=63645e42755068c308d66d74ded5133395dfef816360dc8106e0bbc247ee49bd
      --build-arg "PRIVATE_PROVIDER_WHEEL_SHA256=$(sha256sum "$RUNNER_TEMP/capability-fixture.whl"|cut -d' ' -f1)")
  else
    target=market-api
    if [[ $role == worker ]]; then target=execution-worker; fi
    docker buildx build --load --target "$target" -t "base-$role" --metadata-file "$out/base-$role.build" .
    cat Dockerfile > "$RUNNER_TEMP/recipe"
    echo "FROM $target AS source" >> "$RUNNER_TEMP/recipe"
  fi
  if [[ $role != fixture ]]; then
    cat "$RUNNER_TEMP/recipe" "$d/Dockerfile" > "$RUNNER_TEMP/control"
    docker buildx build --load -f "$RUNNER_TEMP/control" --target "$role" --metadata-file "$out/old-$role.build" -t "old-$role" "$context"
  fi
  cp "$RUNNER_TEMP/poc-sqlite.deb" "$context/"
  sed "/^USER 0$/r $d/remediate.dockerfile" "$d/Dockerfile" >> "$RUNNER_TEMP/recipe"
  docker buildx build --load -f "$RUNNER_TEMP/recipe" --target "$role" "${args[@]}" --metadata-file "$out/min-$role.build" -t "min-$role" "$context"
done
