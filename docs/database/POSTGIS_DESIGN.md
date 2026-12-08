# PostGIS design

Use geography(Point,4326) for online observations so distance operations use geographic units. Validate latitude/longitude and accuracy before construction; coordinates are stored longitude-first where the constructor requires it.

Filter by authorized epoch and time before spatial work. Use a GiST index for approved spatial queries, alongside epoch/time indexes for latest evidence. Never expose an endpoint that returns nearby owners or all lost devices.

A report's accuracy radius is uncertainty, not a safe search boundary or exact distance to a phone. Map rendering must retain that distinction. Encrypted BLE sighting payloads cannot be passed into server PostGIS queries; owner-side interpretation is a separate design.

Benchmark realistic tenant/epoch predicates and retention deletion patterns before partitioning. See [indexing](INDEXING.md), [location services](../mobile/LOCATION_SERVICES.md), and [location privacy](../security/LOCATION_PRIVACY.md).
