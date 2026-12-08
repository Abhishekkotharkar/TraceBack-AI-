import Combine
import CoreLocation
import Foundation
import UIKit

struct LocationObservation: Codable, Equatable, Sendable {
    let latitude: Double
    let longitude: Double
    let accuracyMeters: Double
    let observedAt: Date
    let isApproximate: Bool

    func isUsable(at now: Date = Date()) -> Bool {
        latitude.isFinite && longitude.isFinite && accuracyMeters.isFinite
            && (-90...90).contains(latitude) && (-180...180).contains(longitude)
            && accuracyMeters >= 0 && observedAt.timeIntervalSince(now) <= 5
            && now.timeIntervalSince(observedAt) <= 300
    }
}

/// One foreground observation, only after both purpose consent and OS authorization.
/// Coordinates stay in memory; server ingestion/history is not configured in this phase.
@MainActor
final class LocationService: NSObject, ObservableObject, CLLocationManagerDelegate {
    @Published private(set) var authorizationText = "Not requested"
    @Published private(set) var accuracyText = "Unknown precision"
    @Published private(set) var latest: LocationObservation?
    @Published private(set) var errorMessage: String?
    @Published private(set) var isRequesting = false

    private let manager: CLLocationManager
    private var timeout: Task<Void, Never>?
    private var observers: [NSObjectProtocol] = []

    override init() {
        manager = CLLocationManager()
        super.init()
        manager.desiredAccuracy = kCLLocationAccuracyHundredMeters
        manager.allowsBackgroundLocationUpdates = false
        manager.pausesLocationUpdatesAutomatically = true
        manager.delegate = self
        refreshAuthorization()
        observers.append(NotificationCenter.default.addObserver(forName: UIApplication.didEnterBackgroundNotification,
                                                                object: nil, queue: .main) { [weak self] _ in
            Task { @MainActor [weak self] in self?.stopAndClear() }
        })
        observers.append(NotificationCenter.default.addObserver(forName: UIApplication.didBecomeActiveNotification,
                                                                object: nil, queue: .main) { [weak self] _ in
            Task { @MainActor [weak self] in self?.refreshAuthorization() }
        })
    }

    deinit { observers.forEach(NotificationCenter.default.removeObserver) }

    func requestPermission() {
        guard UIApplication.shared.applicationState == .active else { return }
        if manager.authorizationStatus == .notDetermined {
            manager.requestWhenInUseAuthorization()
        } else {
            refreshAuthorization()
            if !isAuthorized { errorMessage = "Location is denied or restricted. You can continue using your passport, or change permission in Settings." }
        }
    }

    func requestCurrentLocation(consentGranted: Bool) {
        refreshAuthorization()
        guard consentGranted else {
            stopAndClear()
            errorMessage = "Agree to the location purpose before requesting an observation."
            return
        }
        guard UIApplication.shared.applicationState == .active else {
            stopAndClear()
            errorMessage = "Open TraceBack to request a location. Background tracking is not enabled."
            return
        }
        guard isAuthorized else {
            stopAndClear()
            errorMessage = "Allow location while using the app to capture an observation. Other device features remain available."
            return
        }
        guard !isRequesting else { return }
        errorMessage = nil
        latest = nil
        isRequesting = true
        manager.requestLocation()
        timeout?.cancel()
        timeout = Task { [weak self] in
            do { try await Task.sleep(nanoseconds: 20_000_000_000) } catch { return }
            guard let self, self.isRequesting else { return }
            self.stopAndClear()
            self.errorMessage = "A fresh location was not available. Try again in an open area."
        }
    }

    func stopAndClear() {
        manager.stopUpdatingLocation()
        timeout?.cancel()
        timeout = nil
        isRequesting = false
        latest = nil
    }

    func refreshAuthorization() {
        switch manager.authorizationStatus {
        case .notDetermined: authorizationText = "Not requested"
        case .restricted: authorizationText = "Restricted by device settings"
        case .denied: authorizationText = "Denied"
        case .authorizedWhenInUse: authorizationText = "Allowed while using the app"
        case .authorizedAlways: authorizationText = "Allowed; TraceBack uses foreground only"
        @unknown default: authorizationText = "Unknown authorization"
        }
        accuracyText = manager.accuracyAuthorization == .reducedAccuracy ? "Approximate location" : "Precise location allowed"
        if !isAuthorized { stopAndClear() }
    }

    private var isAuthorized: Bool {
        manager.authorizationStatus == .authorizedWhenInUse || manager.authorizationStatus == .authorizedAlways
    }

    nonisolated func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        Task { @MainActor [weak self] in self?.refreshAuthorization() }
    }

    nonisolated func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        let approximate = manager.accuracyAuthorization == .reducedAccuracy
        let observations = locations.map {
            LocationObservation(latitude: $0.coordinate.latitude, longitude: $0.coordinate.longitude,
                                accuracyMeters: $0.horizontalAccuracy, observedAt: $0.timestamp,
                                isApproximate: approximate)
        }
        Task { @MainActor [weak self] in
            guard let self, self.isRequesting, self.isAuthorized,
                  UIApplication.shared.applicationState == .active else { return }
            self.timeout?.cancel()
            self.timeout = nil
            self.isRequesting = false
            self.manager.stopUpdatingLocation()
            guard let observation = observations.filter({ $0.isUsable() }).max(by: { $0.observedAt < $1.observedAt }) else {
                self.latest = nil
                self.errorMessage = "The provider returned an invalid or stale observation. Try again."
                return
            }
            self.latest = observation
            self.errorMessage = nil
        }
    }

    nonisolated func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        Task { @MainActor [weak self] in
            guard let self, self.isRequesting else { return }
            self.stopAndClear()
            self.errorMessage = "Location is unavailable. Check permission and device Location Services, then try again."
        }
    }
}
