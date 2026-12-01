import SwiftUI
import WidgetKit

private struct CompanionEntry: TimelineEntry {
    let date: Date
    let snapshot: WidgetSnapshot?
}

private struct CompanionProvider: TimelineProvider {
    func placeholder(in context: Context) -> CompanionEntry {
        CompanionEntry(date: Date(), snapshot: nil)
    }

    func getSnapshot(in context: Context,
                     completion: @escaping (CompanionEntry) -> Void) {
        completion(CompanionEntry(date: Date(), snapshot: WidgetSnapshotStore.shared()?.read()))
    }

    func getTimeline(in context: Context,
                     completion: @escaping (Timeline<CompanionEntry>) -> Void) {
        let now = Date()
        let entry = CompanionEntry(date: now, snapshot: WidgetSnapshotStore.shared()?.read())
        // The app requests a reload when state changes. The fallback only ages the status label.
        completion(Timeline(entries: [entry], policy: .after(now.addingTimeInterval(12 * 60 * 60))))
    }
}

private struct CompanionWidgetView: View {
    let entry: CompanionEntry

    var body: some View {
        HStack(spacing: 4) {
            VStack(alignment: .leading, spacing: 6) {
                Text("WILDBOUND")
                    .font(.system(size: 9, weight: .semibold, design: .rounded))
                    .tracking(1.5)
                Spacer(minLength: 0)
                Text("Forest 01")
                    .font(.system(size: 18, weight: .semibold, design: .serif))
                Text(status)
                    .font(.system(size: 11))
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
            }
            Spacer(minLength: 0)
            if entry.snapshot?.usesForestSpiritIllustration == true {
                Image(entry.snapshot?.poseID == "curious"
                      ? "ForestSpiritCurious" : "ForestSpiritResting")
                    .resizable()
                    .scaledToFit()
                    .frame(width: 72, height: 88)
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .accessibilityHidden(true)
            } else {
                Image(systemName: "pawprint.fill")
                    .font(.system(size: 38))
                    .frame(width: 72, height: 88)
                    .accessibilityHidden(true)
            }
        }
        .padding(12)
        .foregroundStyle(Color(red: 0.11, green: 0.25, blue: 0.22))
        .containerBackground(Color(red: 0.92, green: 0.92, blue: 0.86), for: .widget)
        .widgetURL(WidgetSnapshot.openURL)
        .accessibilityLabel("Forest 01. \(status). Open Wildbound.")
    }

    private var status: String {
        guard let snapshot = entry.snapshot else { return "Open to meet your companion" }
        guard snapshot.usesForestSpiritIllustration else { return "Open to meet your companion" }
        if snapshot.isStale(at: entry.date) { return "Open to check in" }
        return snapshot.poseID == "curious" ? "Curious after an adventure" : "Resting nearby"
    }
}

@main
struct WildboundCompanionWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: WidgetSnapshot.widgetKind, provider: CompanionProvider()) { entry in
            CompanionWidgetView(entry: entry)
        }
        .configurationDisplayName("Forest 01")
        .description("Your Wildbound companion, at a glance.")
        .supportedFamilies([.systemSmall])
    }
}
