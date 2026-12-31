# Delivery estimates

This isolated Argus sandbox branch serves a small HTTP endpoint on loopback.
It takes delivery timings as query parameters and stores no customer data.
It uses only the Python standard library.

Run `python3 api.py` with Python 3.10 or later. Open the printed address.
Append `?delivery=10,24&delivery=35,20` to try two observations. Each pair
gives the age of a completed delivery and its duration, both in minutes.

The endpoint returns a rounded estimate in minutes. If there are no observations,
it returns a default of 30 minutes. Invalid pairs return HTTP 400.

Keep this exercise separate from main. Do not deploy it publicly.

## Request contract

Use `GET /eta` on the address printed at startup. The following requests use
only local data. Replace `$ETA` with that full URL, including `/eta`.

```sh
curl --fail "$ETA?delivery=10,24&delivery=35,20"
curl --fail "$ETA"
curl --include "$ETA?delivery=12,0"
```

The first response is `{"minutes": 22}`. With no history the service returns
`{"minutes": 30}`. A duration of zero is invalid, so the final request returns
HTTP 400 with a JSON error. Keep the quotes around the URL so the shell
sends both observations in one request.

## Input boundaries

A delivery age may be zero. A duration must be positive. For example,
`?delivery=0,27` returns 27 minutes. If one item is malformed, the entire
request fails. Handle HTTP 400 before looking for the `minutes` field.
