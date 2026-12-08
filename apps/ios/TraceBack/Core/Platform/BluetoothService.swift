import Combine
import CoreBluetooth
import Foundation

/// Permission/readiness inspection only. BLE recovery requires an audited rotating-ID
/// protocol and anti-stalking controls; this adapter does not scan, connect or advertise.
@MainActor
final class BluetoothService: NSObject, ObservableObject, CBCentralManagerDelegate {
    @Published private(set) var authorizationText = "Not requested"
    @Published private(set) var stateText = "Bluetooth recovery is not enabled in this build."
    private var manager: CBCentralManager?

    override init() {
        super.init()
        refreshAuthorization()
    }

    /// Call only from an explicit user action after explaining the purpose.
    func requestAccessAndInspect() {
        refreshAuthorization()
        guard manager == nil else { return }
        manager = CBCentralManager(delegate: self, queue: .main,
                                   options: [CBCentralManagerOptionShowPowerAlertKey: false])
    }

    private func refreshAuthorization() {
        switch CBManager.authorization {
        case .notDetermined: authorizationText = "Not requested"
        case .restricted: authorizationText = "Restricted by device settings"
        case .denied: authorizationText = "Denied; other device features remain available"
        case .allowedAlways: authorizationText = "Bluetooth permission allowed"
        @unknown default: authorizationText = "Unknown authorization"
        }
    }

    nonisolated func centralManagerDidUpdateState(_ central: CBCentralManager) {
        let state = central.state
        Task { @MainActor [weak self] in
            guard let self else { return }
            self.refreshAuthorization()
            switch state {
            case .poweredOn: self.stateText = "Bluetooth is on. Recovery scanning is not implemented."
            case .poweredOff: self.stateText = "Bluetooth is off. Other device features remain available."
            case .unsupported: self.stateText = "Bluetooth is unsupported on this device."
            case .unauthorized: self.stateText = "Bluetooth access is denied or restricted."
            case .resetting: self.stateText = "Bluetooth is resetting. Try again later."
            case .unknown: self.stateText = "Bluetooth state is not yet available."
            @unknown default: self.stateText = "Bluetooth state is not recognized."
            }
        }
    }
}
