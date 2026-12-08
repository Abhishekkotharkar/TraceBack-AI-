import SwiftUI
import UIKit

enum TraceBackColors {
    static let canvas = adaptive(0xF6F8FC, 0x101724)
    static let surface = adaptive(0xFFFFFF, 0x182230)
    static let ink = adaptive(0x17243B, 0xE8EEF8)
    static let muted = adaptive(0x53647A, 0xADBBD0)
    static let line = adaptive(0xE9EDF4, 0x293648)
    static let blue = adaptive(0x2262D0, 0x75AAFF)
    static let teal = adaptive(0x127666, 0x55D7C0)
    static let amber = adaptive(0x805900, 0xF0BD62)

    private static func adaptive(_ light: UInt32, _ dark: UInt32) -> Color {
        Color(uiColor: UIColor { traits in
            let hex = traits.userInterfaceStyle == .dark ? dark : light
            return UIColor(red: CGFloat((hex >> 16) & 255) / 255,
                           green: CGFloat((hex >> 8) & 255) / 255,
                           blue: CGFloat(hex & 255) / 255, alpha: 1)
        })
    }
}

struct TraceBackPage<Content: View>: View {
    let title: LocalizedStringKey
    let subtitle: LocalizedStringKey
    let content: () -> Content

    init(title: LocalizedStringKey, subtitle: LocalizedStringKey, @ViewBuilder content: @escaping () -> Content) {
        self.title = title
        self.subtitle = subtitle
        self.content = content
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                VStack(alignment: .leading, spacing: 8) {
                    Text(title).font(.largeTitle.bold()).foregroundStyle(TraceBackColors.ink)
                        .accessibilityAddTraits(.isHeader)
                    Text(subtitle).font(.body).foregroundStyle(TraceBackColors.muted)
                }
                content()
            }
            .frame(maxWidth: 680, alignment: .leading)
            .padding(20)
            .frame(maxWidth: .infinity)
        }
        .background(TraceBackColors.canvas.ignoresSafeArea())
        .navigationBarTitleDisplayMode(.inline)
        .scrollDismissesKeyboard(.interactively)
    }
}

struct TraceBackPanel<Content: View>: View {
    let content: () -> Content
    init(@ViewBuilder content: @escaping () -> Content) { self.content = content }
    var body: some View {
        VStack(alignment: .leading, spacing: 16, content: content)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(20)
            .background(TraceBackColors.surface, in: RoundedRectangle(cornerRadius: 14))
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(TraceBackColors.line, lineWidth: 1))
    }
}

struct TraceBackPrimaryButton: View {
    @Environment(\.colorScheme) private var colorScheme
    let title: LocalizedStringKey
    var busy = false
    var disabled = false
    var identifier = ""
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            HStack(spacing: 12) {
                if busy { ProgressView().tint(colorScheme == .dark ? TraceBackColors.canvas : .white) }
                Text(title).font(.headline).multilineTextAlignment(.center)
            }
            .frame(maxWidth: .infinity, minHeight: 48)
        }
        .buttonStyle(.borderedProminent)
        .tint(TraceBackColors.blue)
        .foregroundStyle(colorScheme == .dark ? TraceBackColors.canvas : .white)
        .disabled(busy || disabled)
        .accessibilityIdentifier(identifier)
    }
}

struct TraceBackStatus: View {
    let title: LocalizedStringKey
    let detail: String
    var symbol = "info.circle"
    var attention = false
    var body: some View {
        TraceBackPanel {
            Label(title, systemImage: symbol)
                .font(.headline)
                .foregroundStyle(attention ? TraceBackColors.amber : TraceBackColors.teal)
            Text(detail).font(.subheadline).foregroundStyle(TraceBackColors.muted)
                .fixedSize(horizontal: false, vertical: true)
        }
    }
}

struct TraceBackValueRow: View {
    let title: String
    let value: String
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.caption).foregroundStyle(TraceBackColors.muted)
            Text(value).font(.body).foregroundStyle(TraceBackColors.ink)
                .textSelection(.enabled)
        }
        .accessibilityElement(children: .combine)
    }
}

struct TraceBackNavigationRow: View {
    let route: IOSRoute
    var body: some View {
        NavigationLink(value: route) {
            HStack(spacing: 12) {
                Image(systemName: route.symbol).font(.title3)
                    .frame(width: 28).foregroundStyle(TraceBackColors.blue)
                Text(route.title).font(.body.weight(.medium))
                Spacer(minLength: 8)
                Image(systemName: "chevron.right").font(.caption.bold()).foregroundStyle(TraceBackColors.muted)
            }
            .foregroundStyle(TraceBackColors.ink)
            .frame(minHeight: 48)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityIdentifier("route.\(route.rawValue)")
    }
}

struct StoreMessage: View {
    @ObservedObject var store: AppStore
    var body: some View {
        if let message = store.message, !message.isEmpty {
            TraceBackStatus(title: "Account update", detail: message, attention: true)
                .accessibilityIdentifier("status.message")
        }
    }
}

extension View {
    func tracebackField() -> some View {
        self.padding(14)
            .frame(minHeight: 48)
            .background(TraceBackColors.canvas, in: RoundedRectangle(cornerRadius: 10))
            .overlay(RoundedRectangle(cornerRadius: 10).stroke(TraceBackColors.line, lineWidth: 1))
    }
}
