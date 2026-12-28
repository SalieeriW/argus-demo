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
