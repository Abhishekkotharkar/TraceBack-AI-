import SwiftUI

@main
@MainActor
struct TraceBackApp: App {
    @UIApplicationDelegateAdaptor(TraceBackAppDelegate.self) private var delegate
    @StateObject private var store = AppStore()
    @Environment(\.scenePhase) private var scenePhase
    var body: some Scene {
        WindowGroup {
            TraceBackRootView(store: store)
                .onChange(of: scenePhase) { _, phase in
                    if phase != .active { store.pauseForBackground() }
                }
        }
    }
}
