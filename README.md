# Delivery estimates with live freshness policy

An internal HTTP service. Only completed deliveries less than one hour old
contribute to the estimate. Set the contents of the read-only file named by
`ESTIMATE_POLICY_FILE` to one of these two values.

* `fallback` returns the default 30 minutes when the fresh sample is empty.
* `require-fresh` refuses to make an unsupported estimate and returns HTTP 503.

GET `/eta?delivery=10,24&delivery=35,20` returns 22 minutes. Each pair is
age and duration in minutes. Negative ages, durations outside 1–1,440 minutes,
more than 250 entries or malformed pairs return HTTP 400. GET `/version`
returns the image revision. GET `/policy` reads the policy in force for that
instance. A missing or invalid policy makes both /eta and /policy return 503.

## Build and run

Build from a clean Git tree. Use an internal network for this unauthenticated
endpoint. This example starts a short-lived container on loopback with a
read-only policy directory and an existing OTLP/HTTP collector.

```sh
REVISION=$(git rev-parse HEAD)
git archive "$REVISION" | docker build --build-arg REVISION="$REVISION" -t "estimates:$REVISION" -
mkdir -p policy
printf '%s\n' fallback > policy/mode
docker run --rm --read-only --tmpfs /tmp -p 127.0.0.1:8000:8000 \
  -v "$PWD/policy:/etc/estimates:ro" -e ESTIMATE_POLICY_FILE=/etc/estimates/mode \
  -e OTEL_SERVICE_NAME -e OTEL_RESOURCE_ATTRIBUTES -e OTEL_EXPORTER_OTLP_ENDPOINT \
  "estimates:$REVISION"
```

Set the last three environment variables in the parent shell. Include
`deployment.environment.name` in the resource attributes. Use a collector
address reachable inside the container. Each application process gets its own
instance identity. A Kubernetes ConfigMap can supply the policy. Mount the
directory without subPath. Check /policy on each replica after an update as
projected volumes can lag the API.

## Telemetry

The gauge `eta.unavailable_ratio` measures HTTP 503 over the most recent 100
valid estimate requests per worker, including fewer requests after startup.
HTTP 400 is excluded. No traffic is not proof of recovery. The counter
`eta.estimates` distinguishes fresh and fallback answers, invalid requests,
insufficient history and unreadable policies. Structured events and server
spans include status. No query string or delivery history is exported.
Compare against ingress totals before attributing failures to this process.
