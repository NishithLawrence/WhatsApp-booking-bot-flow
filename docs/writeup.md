# Making the ride bot safe and measurable

## How would you stop the bot from booking a wrong address?

The prototype keeps pickup and drop in separate fields, asks about missing details and preserves previously collected information. It checks the endpoint pair against a small Bengaluru route catalog and rejects unsupported routes. The review message shows pickup, drop, time, service and a demonstration fare. The customer can correct an endpoint and review the updated estimate before sending explicit confirmation. Confirmation only changes the simulated session state.

For production, resolve each address with a mapping provider and store its place ID, coordinates and formatted address. When there are multiple matches or a partial result, show candidates with locality and city and ask the customer to choose. Offer a map pin, entrance or landmark for large buildings and complex pickup zones. Validate service coverage and route feasibility, then read back both resolved endpoints with the pickup time and fare. Any edit should invalidate the previous confirmation. Dispatch should require a confirmation tied to the exact reviewed version, with an idempotency key to prevent duplicate bookings on retries. Provide a human handoff for unresolved or accessibility-sensitive pickups.

## How would you measure whether the bot is working well after launch?

Instrument the funnel from the first ride request through details collected, address selected, quote shown, confirmation, dispatch and completed ride. Track confirmed bookings per eligible session, abandonment at each step, median turns to confirmation and p95 reply latency. Use separate counts for address ambiguity, unsupported routes, extraction errors and service outages. The prototype provides these workflow stages in its responses but does not collect production telemetry.

Use a consented, redacted and manually labeled sample to measure per-field extraction accuracy and address resolution accuracy. Track wrong-pickup and wrong-drop incidents per completed booking, plus cancellations and support contacts linked to location errors. Slice by language, area, service type and whether the user corrected an address. During a limited rollout, compare with the existing booking channel, review flagged conversations weekly and treat wrong-location incidents and duplicate dispatches as launch guardrails. Keep raw addresses out of general analytics and apply a limited retention period to any samples used for quality review.
