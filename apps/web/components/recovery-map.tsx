export function RecoveryMap({ large = false }: { large?: boolean }) {
  if (process.env.NODE_ENV === "production") {
    return (
      <div
        className="map-card"
        style={large ? { height: 360 } : undefined}
        role="status"
        aria-label="No server-saved device location is available"
      >
        <div className="map-context">
          <strong>Location unavailable</strong>
          <span>No server-saved device location is available.</span>
        </div>
      </div>
    );
  }

  return (
    <div
      className="map-card"
      style={large ? { height: 360 } : undefined}
      role="img"
      aria-label="Development illustration with a simulated marker; not device location"
    >
      <div className="map-water" />
      <div className="road r1" />
      <div className="road r2" />
      <div className="road r3" />
      <span className="map-label l1">Indiranagar</span>
      <span className="map-label l2">HAL 2nd Stage</span>
      <span className="map-label l3">Domlur</span>
      <div className="map-pin" />
      <div className="map-context">
        <strong>Development illustration</strong>
        <span>Simulated marker · not device location</span>
      </div>
    </div>
  );
}
