import SwiftUI
import LocalAuthentication

struct PhoneLoginView: View {
    @ObservedObject var store: AppStore
    let onChallenge: () -> Void

    var body: some View {
        TraceBackPage(title: "Welcome back", subtitle: "Sign in or register with your mobile number.") {
            TraceBackPanel {
                Text("Mobile number").font(.headline)
                TextField("+91 98765 43210", text: $store.phone)
                    .keyboardType(.phonePad).textContentType(.telephoneNumber)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
                    .tracebackField().accessibilityLabel("Mobile number")
                    .accessibilityIdentifier("auth.phone")
                Text("Include your country code. We use this number to verify access to your account.")
                    .font(.subheadline).foregroundStyle(TraceBackColors.muted)
                TraceBackPrimaryButton(title: "Send verification code", busy: store.busy, identifier: "auth.sendOTP") {
                    Task {
                        await store.sendOTP()
                        if store.challenge != nil { onChallenge() }
                    }
                }
            }
            StoreMessage(store: store)
            TraceBackPanel {
                TraceBackNavigationRow(route: .accountRecovery)
                TraceBackNavigationRow(route: .providers)
            }
            Text("Development build: SMS delivery may be unavailable. A code explicitly labeled as a development code is only for the local development service.")
                .font(.footnote).foregroundStyle(TraceBackColors.muted)
        }
    }
}

struct OTPView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Verify your number", subtitle: "Enter the six-digit code for your mobile number.") {
            TraceBackPanel {
                TextField("Verification code", text: $store.code)
                    .keyboardType(.numberPad).textContentType(.oneTimeCode)
                    .tracebackField().accessibilityIdentifier("auth.code")
                TraceBackPrimaryButton(title: "Verify and continue", busy: store.busy, identifier: "auth.verifyOTP") {
                    Task { await store.verifyOTP() }
                }
                Button("Send a new code") { Task { await store.sendOTP() } }
                    .frame(minHeight: 44).disabled(store.busy)
                Text("Codes expire and can only be used once. Too many attempts may temporarily block verification.")
                    .font(.footnote).foregroundStyle(TraceBackColors.muted)
            }
            #if DEBUG
            if let code = store.challenge?.devCode {
                TraceBackStatus(title: "Development code", detail: code + " - returned by the development service; not an SMS delivery confirmation.", attention: true)
            }
            #endif
            StoreMessage(store: store)
        }
    }
}

struct RegistrationView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Set up your account", subtitle: "Your verified number links your devices to your account.") {
            TraceBackStatus(title: "Account available", detail: "Phone verification creates your account or signs you into an existing one. Register this iPhone to create its Device Passport.", symbol: "checkmark.circle")
            TraceBackPanel {
                TraceBackNavigationRow(route: .permissions)
                TraceBackNavigationRow(route: .addDevice)
                TraceBackNavigationRow(route: .backupCode)
                TraceBackNavigationRow(route: .providers)
            }
            StoreMessage(store: store)
        }
    }
}

struct ProviderOptionsView: View {
    var body: some View {
        TraceBackPage(title: "Other sign-in options", subtitle: "Use phone verification for this build.") {
            TraceBackStatus(title: "Sign in with Apple unavailable", detail: "Apple sign-in and account linking are not configured. No Apple credentials are collected by this build.", symbol: "apple.logo", attention: true)
            TraceBackStatus(title: "Google sign-in unavailable", detail: "Google identity linking and the iOS sign-in configuration are not available. Phone sign-in remains available.", symbol: "person.badge.key", attention: true)
            TraceBackNavigationRow(route: .login)
        }
    }
}

struct AccountRecoveryView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Recover your account", subtitle: "Use your phone number and a previously saved recovery code.") {
            TraceBackPanel {
                TextField("Mobile number with country code", text: $store.phone)
                    .keyboardType(.phonePad).textContentType(.telephoneNumber).tracebackField()
                    .accessibilityIdentifier("recovery.phone")
                SecureField("Backup recovery code", text: $store.recoveryCode)
                    .textInputAutocapitalization(.never).autocorrectionDisabled().tracebackField()
                    .accessibilityIdentifier("recovery.code")
                TraceBackPrimaryButton(title: "Recover account", busy: store.busy, identifier: "recovery.submit") {
                    Task { await store.recoverAccount() }
                }
                Text("Recovery codes are single-use. After recovery, use Sign out of all sessions in Security settings if you need to revoke earlier access. If you still receive messages on this number, you can sign in with a new OTP instead.")
                    .font(.footnote).foregroundStyle(TraceBackColors.muted)
            }
            StoreMessage(store: store)
            TraceBackNavigationRow(route: .login)
        }
    }
}

struct SecurityView: View {
    @ObservedObject var store: AppStore
    @State private var confirmAllSignOut = false
    @State private var unlocked = false
    var body: some View {
        TraceBackPage(title: "Security settings", subtitle: "Protect access to your account and recovery records.") {
            if store.appPINConfigured && !unlocked {
                TraceBackPanel {
                    Text("This settings page is protected by your local app PIN or iPhone authentication.")
                    SecureField("App PIN", text: $store.appPIN).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder)
                    Button("Unlock with app PIN") { unlocked = store.verifyAppPIN();if unlocked { store.appPIN = "" } }.frame(minHeight: 44)
                    Button("Unlock with iPhone authentication") { confirmDeviceAuthentication() }.frame(minHeight: 44)
                }
                StoreMessage(store: store)
            } else {
            TraceBackStatus(title: "Protected on this iPhone", detail: "Session credentials and installation signing material use non-synchronizing Keychain items. Keychain storage does not provide location after an app is deleted.", symbol: "lock.shield")
            TraceBackPanel {
                SecureField("Set 6 to 12 digit app PIN", text: $store.appPIN).keyboardType(.numberPad).textContentType(.newPassword).privacySensitive().textFieldStyle(.roundedBorder)
                Button("Save app PIN") { store.configureAppPIN();unlocked = true }.frame(minHeight: 44).disabled(store.appPIN.count < 6)
                Text("Sensitive rescue actions also request iPhone authentication. This app lock cannot prevent shutdown or factory reset.").font(.footnote)
            }
            TraceBackPanel {
                TraceBackNavigationRow(route: .backupCode)
                TraceBackNavigationRow(route: .accountRecovery)
                TraceBackNavigationRow(route: .providers)
            }
            TraceBackPanel {
                Button("Sign out of this iPhone", role: .destructive) { Task { await store.signOut() } }
                    .frame(minHeight: 44).disabled(store.busy).accessibilityIdentifier("security.signOut")
                Button("Sign out of all sessions", role: .destructive) { confirmAllSignOut = true }
                    .frame(minHeight: 44).disabled(store.busy)
                Button("Clear only this local session", role: .destructive) { Task { await store.clearLocalSession() } }
                    .frame(minHeight: 44).disabled(store.busy)
                Text("Use local clearing if the service cannot be reached. It removes access on this iPhone; server revocation is not confirmed.")
                    .font(.footnote).foregroundStyle(TraceBackColors.muted)
            }
            StoreMessage(store: store)
            }
        }
        .onAppear { if !store.appPINConfigured { unlocked = true } }
        .confirmationDialog("Sign out of all sessions?", isPresented: $confirmAllSignOut, titleVisibility: .visible) {
            Button("Sign out everywhere", role: .destructive) { Task { await store.logoutAll() } }
        } message: { Text("You will need to sign in again on your devices. Location collection on this iPhone will stop.") }
    }

    private func confirmDeviceAuthentication() {
        let context=LAContext();var error:NSError?
        guard context.canEvaluatePolicy(.deviceOwnerAuthentication,error:&error) else { store.message=error?.localizedDescription ?? "Device authentication is unavailable.";return }
        context.evaluatePolicy(.deviceOwnerAuthentication,localizedReason:"Unlock TraceBack security settings") { success,failure in
            DispatchQueue.main.async { unlocked=success;if !success { store.message=failure?.localizedDescription ?? "Authentication was cancelled." } }
        }
    }
}

struct BackupRecoveryCodeView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Recovery code", subtitle: "Keep a recovery code in a secure place outside this phone.") {
            if let code = store.backupRecoveryCode {
                TraceBackPanel {
                    Label("Save this code now", systemImage: "key.horizontal").font(.headline)
                    Text(code).font(.system(.body, design: .monospaced)).textSelection(.enabled)
                        .privacySensitive().accessibilityIdentifier("security.backupCode")
                    Text("This code is shown only during this session. It grants access to your account and can only be used once.")
                        .font(.footnote).foregroundStyle(TraceBackColors.muted)
                    Button("I have saved it") { store.backupRecoveryCode = nil }.frame(minHeight: 44)
                }
            } else {
                TraceBackStatus(title: "A separate way back in", detail: "Generate a code while signed in. Never share it with a retailer, support caller, or someone claiming to have found your phone.", symbol: "key.horizontal")
                TraceBackPrimaryButton(title: "Generate recovery code", busy: store.busy) {
                    Task { await store.generateRecoveryCode() }
                }
            }
            StoreMessage(store: store)
        }
        .onDisappear { store.backupRecoveryCode = nil }
    }
}
