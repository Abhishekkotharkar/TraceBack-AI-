import SwiftUI

struct DevicesView: View {
    @ObservedObject var store: AppStore
    @State private var showingDeviceDetails = false
    var body: some View {
        TraceBackPage(title: "My Devices", subtitle: "Your registered devices and ownership records.") {
            TraceBackPanel {
                HStack {
                    Label("Registered devices", systemImage: "iphone").font(.headline)
                    Spacer()
                    Text(store.devices.count, format: .number).font(.title2.bold())
                }
                Text("Registration confirms an installation identity. It does not mean the device is reporting location.")
                    .font(.subheadline).foregroundStyle(TraceBackColors.muted)
                TraceBackNavigationRow(route: .addDevice)
            }
            if store.busy { ProgressView("Loading your records").frame(maxWidth: .infinity) }
            if store.devices.isEmpty && !store.busy {
                TraceBackStatus(title: "No device records loaded", detail: "Refresh your list or register this iPhone. An empty list does not change ownership records stored by the service.", symbol: "iphone")
            }
            ForEach(store.devices) { device in
                Button {
                    store.selectedDevice = device
                    showingDeviceDetails = true
                } label: {
                    TraceBackPanel {
                        Label(device.label, systemImage: device.platform == "ios" ? "iphone" : "smartphone").font(.headline)
                        Text(device.platform.uppercased()).font(.caption.weight(.semibold)).foregroundStyle(TraceBackColors.muted)
                        Text("View passport and available actions").font(.subheadline).foregroundStyle(TraceBackColors.blue)
                    }
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("device.\(device.id)")
            }
            TraceBackPrimaryButton(title: "Refresh My Devices", busy: store.busy) { Task { await store.refreshDevices() } }
            StoreMessage(store: store)
        }
        .navigationTitle("TraceBack AI")
        .navigationDestination(isPresented: $showingDeviceDetails) { DeviceDetailsView(store: store) }
        .refreshable { await store.refreshDevices() }
        .task { await store.refreshDevices() }
    }
}

struct DeviceEnrollmentView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Register this iPhone", subtitle: "Create a secure installation identity and your Device Passport.") {
            TraceBackPanel {
                Text("Device label").font(.headline)
                TextField("For example, My iPhone", text: $store.deviceLabel)
                    .textInputAutocapitalization(.words).tracebackField().accessibilityIdentifier("device.label")
                Text("The app shares supported device information such as Apple model and iOS version. These details describe your phone; they do not uniquely identify it. No IMEI is read.")
                    .font(.subheadline).foregroundStyle(TraceBackColors.muted)
                TraceBackPrimaryButton(title: "Register this iPhone", busy: store.busy, identifier: "device.register") {
                    Task { await store.registerDevice() }
                }
            }
            TraceBackStatus(title: "Reinstalled the app?", detail: "If this is an existing device, choose its record in My Devices and use Restore this installation after owner verification. Reinstallation does not prove that hardware is the same.", symbol: "arrow.counterclockwise")
            if store.selectedDevice != nil { TraceBackNavigationRow(route: .passport) }
            StoreMessage(store: store)
        }
    }
}

struct DeviceDetailsView: View {
    @ObservedObject var store: AppStore
    @State private var confirmRestore = false
    var body: some View {
        TraceBackPage(title: "Device details", subtitle: "Review identity and the available recovery controls.") {
            if let device = store.selectedDevice {
                TraceBackPanel {
                    Text(device.label).font(.title2.bold())
                    TraceBackValueRow(title: "Platform", value: device.platform)
                    TraceBackValueRow(title: "Ownership version", value: String(device.ownershipEpoch))
                    Text("No current remote location or command acknowledgement is available in this build.")
                        .font(.subheadline).foregroundStyle(TraceBackColors.muted)
                }
                TraceBackPanel {
                    ForEach([IOSRoute.passport, .location, .lostMode, .transfer], id: \.self) { TraceBackNavigationRow(route: $0) }
                }
                Button("Restore this installation") { confirmRestore = true }
                    .frame(minHeight: 48).disabled(store.busy)
                    .confirmationDialog("Restore this iPhone to this device record?", isPresented: $confirmRestore, titleVisibility: .visible) {
                        Button("Restore verified installation") { Task { await store.restoreDevice(deviceID: device.id) } }
                    } message: {
                        Text("Use this only for a record you own. The service checks ownership, replaces the installation identity, and revokes the previous installation key. Device details alone cannot identify the same physical phone.")
                    }
            } else {
                TraceBackStatus(title: "Select a device first", detail: "Open My Devices and choose the record you want to review.", symbol: "iphone")
            }
            StoreMessage(store: store)
        }
    }
}

struct PassportView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Device Passport", subtitle: "An ownership registry record, with its evidence level clearly shown.") {
            if let device = store.selectedDevice {
                if let passport = store.passport {
                    TraceBackPanel {
                        Label("Private device record", systemImage: "checkmark.shield").font(.headline).foregroundStyle(TraceBackColors.teal)
                        ForEach(passport.displayRows) { row in
                            TraceBackValueRow(title: row.title, value: row.value)
                        }
                    }
                } else {
                    TraceBackStatus(title: "Passport not loaded", detail: "The service must authorize access before this record can be displayed.", symbol: "lock.shield")
                }
                TraceBackPrimaryButton(title: "Refresh passport", busy: store.busy) { Task { await store.loadPassport(deviceID: device.id) } }
            } else {
                TraceBackStatus(title: "Select a registered device", detail: "Register this iPhone or choose one of your records in My Devices.", symbol: "iphone")
            }
            Text("A passport is not proof of legal title, theft status, or a guarantee that a phone is safe to buy.")
                .font(.footnote).foregroundStyle(TraceBackColors.muted)
            StoreMessage(store: store)
        }
        .task(id: store.selectedDevice?.id) {
            if let id = store.selectedDevice?.id { await store.loadPassport(deviceID: id) }
        }
    }
}
