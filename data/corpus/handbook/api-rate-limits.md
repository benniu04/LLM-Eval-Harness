# API Rate Limits

## Standard Limits
The Northwind Robotics API enforces a standard rate limit of 600 requests per minute per
API key. Limits are applied on a rolling 60-second window. Higher limits are available on
enterprise plans and can be requested through your account manager. Rate limits protect
shared infrastructure and keep latency predictable for all customers.

## Rate Limit Headers
Every API response includes rate-limit headers: X-RateLimit-Limit shows your ceiling,
X-RateLimit-Remaining shows the calls left in the current window, and X-RateLimit-Reset
gives the number of seconds until the window resets. Monitor these headers to pace your
integration rather than waiting for errors.

## Handling 429 Responses
When you exceed the limit, the API returns a 429 status with a Retry-After header
indicating how many seconds to wait. Clients should honor Retry-After and use exponential
backoff with jitter for repeated 429s. Do not retry immediately in a tight loop, as that
extends the throttling window.

## Best Practices for Staying Within Limits
Batch related reads where the API offers batch endpoints, cache responses that change
infrequently, and spread non-urgent jobs across time. Subscribe to webhooks instead of
polling for changes. Most integrations that hit the limit are polling far more often than
their data actually changes.

## Concurrency and Burst Behavior
The API tolerates short bursts above the steady-state limit using a small token bucket,
but sustained bursts are throttled. Keep no more than 20 concurrent connections per key.
A burst that drains the bucket is followed by stricter pacing until the bucket refills,
so smooth, steady request rates perform best.
