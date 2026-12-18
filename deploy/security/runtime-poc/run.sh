set -euo pipefail
d=deploy/security/runtime-poc
out=$RUNNER_TEMP/evidence
mkdir -p "$out"
export BUILDX_METADATA_PROVENANCE=max
for role in market worker fixture; do
  args=()
  context=.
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
  cat "$d/Dockerfile" >> "$RUNNER_TEMP/recipe"
  docker buildx build --load -f "$RUNNER_TEMP/recipe" --target "$role" "${args[@]}" --metadata-file "$out/min-$role.build" -t "min-$role" "$context"
done
