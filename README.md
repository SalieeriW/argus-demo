# Delivery estimates

This service returns an ETA from recent delivery timings. It stores no user data. The WSGI endpoint listens only on loopback when run with `python3 api.py`. Use the printed address with `/eta?delivery=10,24&delivery=35,20`. Each pair gives a sample's age and travel time in minutes. This request should return 22 minutes. Invalid pairs return HTTP 400.

## Inspect a real release

Run `python3 runtime/check.py . "$(git rev-parse HEAD)"` with Docker and Python 3.11 or later. This builds the service from the selected commit, starts a read-only container on a random loopback port, sends HTTP requests and stops the container. It checks empty input, normal input, older deliveries, a negative age and the exact serving revision.

Use `python3 runtime/build.py . HEAD` to print the image name for a release. The image contains two separate identifiers.

* `commit` is the full Git SHA of the service code.
* `version` is a digest of the two Git blobs, the HTTP adapter, Dockerfile and pinned dependency inputs.

The adapter exposes both at `/version` and sets `X-Release-Commit` on each response. Connect two separately built images to a weighted reverse proxy on a private network. Record the selected upstream and verify the response revision. Remove the error and revision headers at the public edge. Never expose the diagnostic endpoint or raw request logs outside the deployment.

This branch is for isolated integration checks. Keep the service off the public internet.
