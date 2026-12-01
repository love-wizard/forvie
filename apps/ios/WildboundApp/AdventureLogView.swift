import SwiftUI

private enum ManualActivityKind: String, CaseIterable, Identifiable {
    case walk
    case run
    case hike

    var id: String { rawValue }
    var title: String { rawValue.capitalized }
}

/// An offline B0 entry point. Every saved activity is explicitly a user report.
struct AdventureLogView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.locale) private var locale
    @AppStorage("soundEnabled") private var soundEnabled = true
    @AppStorage("visitHistoryEnabled") private var visitHistoryEnabled = true
    @StateObject private var voicePlayer = PetVoicePlayer()
    @State private var kind: ManualActivityKind = .walk
    @State private var outingKind: ManualActivityKind = .walk
    @State private var durationMinutes = 30
    @State private var draftID = UUID()
    @State private var savedEvent: ActivityEvent?
    @State private var selectedEvent: ActivityEvent?
    @State private var earnedBond = false
    @State private var activeOuting: AccompaniedOuting?
    @State private var currentEncounter: AdventureEncounterEvent?
    @State private var activities: [ActivityEvent] = []
    @State private var allActivitySources: [ActivityEvent] = []
    @State private var memories: [BasicMemory] = []
    @State private var editingMemory: BasicMemory?
    @State private var pendingActivityMemory: BasicMemory?
    @State private var pendingCloudMemory: BasicMemory?
    @State private var cloudMemoryGrant: CompanionCloudMemoryStore.Grant?
    @State private var cloudUploadedMemoryIDs: Set<UUID> = []
    @State private var cloudIntentEventIDs: Set<UUID> = []
    @State private var cloudPendingLocalIDs: Set<UUID> = []
    @State private var cloudSessionAvailable = false
    @State private var cloudUploading = false
    @State private var cloudMessage: String?
    @State private var companionDelivery: CompanionDelivery?
    @State private var memoryExposureID: UUID?
    @State private var recordedMemoryExposureID: UUID?
    @State private var memoryFeedbackMessage: String?
    @State private var requestingCompanion = false
    @State private var editedMemoryContent = ""
    @State private var memoryExportText: String?
    @State private var bondTotal = 0
    @State private var importingWorkouts = false
    @State private var importMessage: String?
    @State private var errorMessage: String?

    var body: some View {
        NavigationStack {
            Form {
                if let activeOuting {
                    Section("Companion outing in progress") {
                        Text("\(activeOuting.activityType.capitalized) · Started \(activeOuting.startedAt.formatted(date: .abbreviated, time: .shortened))")
                        Text("Finish when you return. This timer does not read your location or play sounds outdoors.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                        Button("Finish outing", action: finishOuting)
                            .accessibilityIdentifier("finishOuting")
                        Button("Cancel outing", role: .destructive, action: cancelOuting)
                            .accessibilityIdentifier("cancelOuting")
                    }
                    if let currentEncounter {
                        Section("Imagined encounter") {
                            Text(currentEncounter.line(for: locale))
                                .accessibilityIdentifier("outingEncounterLine")
                            Text(currentEncounter.fiction(for: locale))
                                .font(.footnote)
                            Text("This is your companion's imagined story, not an observed event.")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                    }
                } else {
                    Section("Take your companion along") {
                        Picker("Outing type", selection: $outingKind) {
                            ForEach(ManualActivityKind.allCases) { option in
                                Text(option.title).tag(option)
                            }
                        }
                        Button("Begin outing", action: beginOuting)
                            .accessibilityIdentifier("beginOuting")
                        Text("Start before you leave, finish after at least 15 minutes. This uses a local timer, not GPS.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }

                if let savedEvent {
                    Section("Adventure saved") {
                        Text("\(sourceLabel(savedEvent)) · \(savedEvent.activityType.capitalized)")
                            .accessibilityIdentifier("savedAdventureSource")
                        Text("This \(durationInMinutes(savedEvent))-minute activity is recorded from \(sourceLabel(savedEvent).lowercased()).")
                        Text(earnedBond ? "Bond +1 today" : "Today's bond was already counted")
                        Button("Log another activity") {
                            draftID = UUID()
                            self.savedEvent = nil
                        }
                    }
                } else {
                    Section("Tell me about your activity") {
                        Picker("Activity", selection: $kind) {
                            ForEach(ManualActivityKind.allCases) { option in
                                Text(option.title).tag(option)
                            }
                        }
                        Stepper("Duration: \(durationMinutes) min", value: $durationMinutes,
                                in: 15...180, step: 15)
                        Button("Save adventure", action: save)
                            .accessibilityIdentifier("saveAdventure")
                    }
                    Section {
                        Text("This is your report. Forvie has not verified the activity or your location. One gentle bond point may be earned per day, regardless of distance or intensity.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }

                if let event = selectedEvent ?? savedEvent {
                    let story = AdventureStory.make(for: event,
                                                    activities: allActivitySources,
                                                    memories: memories)
                    Section("Activity source") {
                        Text(story.fact)
                        if hasBothSources(event) {
                            Text("Your report and an Apple Health workout refer to this same activity. Both sources are kept in your journal.")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                        Text(event.sourceType == .verifiedActivity
                             ? "Workout summary from Apple Health; location was not read."
                             : hasBothSources(event)
                                ? "Neither source verifies an outdoor location."
                                : "Based only on your report; location was not checked.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                        if memories.contains(where: {
                            $0.sourceType == memorySource(for: event) &&
                            $0.sourceRef == event.eventID.uuidString
                        }) {
                            Text("Activity saved to this iPhone's companion memories")
                        } else {
                            Button("Remember this activity") {
                                pendingActivityMemory = BasicMemory(
                                    memoryID: UUID(), petID: event.petID,
                                    sourceType: memorySource(for: event),
                                    sourceRef: event.eventID.uuidString,
                                    content: story.fact,
                                    consentVersion: event.consentVersion,
                                    createdAt: Date()
                                )
                            }
                            .accessibilityIdentifier("rememberActivity")
                        }
                    }
                    Section("Fictional story") {
                        Text(story.fiction)
                        if !fictionalEncounters(for: event).isEmpty,
                           let scheduler = try? AdventureEncounterScheduler.bundled() {
                            let encounters = fictionalEncounters(for: event)
                            ForEach(encounters, id: \.beatIndex) { beat in
                                if let imagined = scheduler.event(id: beat.id) {
                                    Text("\(beat.elapsedSeconds / 60) min · \(imagined.line(for: locale))")
                                }
                            }
                        }
                        if let continuity = story.continuity {
                            Text(continuity)
                                .accessibilityIdentifier("rememberedStoryClue")
                        }
                        Text("This scene is imagined. It did not happen at a verified real place.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                        Button(voicePlayer.isSpeaking
                               ? "Stop companion voice" : "Hear companion voice") {
                            if voicePlayer.isSpeaking {
                                voicePlayer.stop()
                            } else {
                                voicePlayer.play(story.spokenLine)
                            }
                        }
                        .disabled(!soundEnabled && !voicePlayer.isSpeaking)
                        .accessibilityIdentifier(voicePlayer.isSpeaking
                                                 ? "stopCompanionVoice" : "hearCompanionVoice")
                        if !soundEnabled {
                            Text("Sound is off in Life Lab settings.")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                        if memories.contains(where: {
                            $0.sourceType == .fictionalEvent &&
                            $0.sourceRef == event.eventID.uuidString
                        }) {
                            Text("Saved to this iPhone's companion memories")
                        } else {
                            Button("Remember this story") { remember(event, story: story) }
                                .accessibilityIdentifier("rememberStory")
                        }
                    }
                    if canRequestCompanion(for: event) {
                        Section("Companion reflection") {
                            Button(requestingCompanion ? "Asking companion…" :
                                   "Ask companion about this activity") {
                                Task { await requestCompanion(for: event) }
                            }
                            .disabled(requestingCompanion)
                            .accessibilityIdentifier("requestCompanionReflection")
                            Text("The service chooses a safe intent and tone from the activity and memories you selected for cloud sharing. The words below come from this app or your saved memory.")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                            if let companionDelivery {
                                switch companionDelivery {
                                case .model(.recap(let tone)):
                                    Text("Companion chose a \(tone.title.lowercased()) recap")
                                    Text(story.fiction)
                                case .model(.recall(let memory, let tone)):
                                    Text("Companion chose a \(tone.title.lowercased()) memory")
                                    Text(memory.content)
                                        .id(memoryExposureID)
                                        .onAppear {
                                            if let exposureID = memoryExposureID {
                                                recordDisplayedMemoryReference(
                                                    memory, for: event, exposureID: exposureID)
                                            }
                                        }
                                    if visitHistoryEnabled,
                                       let exposureID = memoryExposureID,
                                       recordedMemoryExposureID == exposureID {
                                        Button("Memory content is wrong") {
                                            recordMemoryFeedback(.wrongContent,
                                                                 exposureID: exposureID,
                                                                 petID: event.petID)
                                        }
                                        .accessibilityIdentifier("memoryContentFeedback")
                                        Button("Memory source is wrong") {
                                            recordMemoryFeedback(.wrongSource,
                                                                 exposureID: exposureID,
                                                                 petID: event.petID)
                                        }
                                        .accessibilityIdentifier("memorySourceFeedback")
                                        Text("Feedback stays on this iPhone and can be deleted with local visit history.")
                                            .font(.footnote)
                                            .foregroundStyle(.secondary)
                                    }
                                    if let memoryFeedbackMessage {
                                        Text(memoryFeedbackMessage)
                                            .font(.footnote)
                                    }
                                case .model(.silent), .silent:
                                    Text("Your companion is quiet right now.")
                                case .localRecap:
                                    Text("Offline companion story")
                                    Text(story.fiction)
                                }
                            }
                        }
                    }
                }

                Section("Apple Health workouts") {
                    if AppCapabilities.healthImportAvailable() {
                        Button(importingWorkouts ? "Reading workouts…" : "Import recent workouts") {
                            Task { await importWorkouts() }
                        }
                        .disabled(importingWorkouts)
                        Text("Optional. Forvie asks to read workouts only when you tap Import. It stores a small activity summary on this device; no route or raw health record is uploaded.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    } else {
                        Text("Apple Health import requires the full capability build. Manual adventures and companion outings work in this playtest.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                            .accessibilityIdentifier("healthImportRequiresFullBuild")
                    }
                    if let importMessage {
                        Text(importMessage)
                            .font(.footnote)
                    }
                }

                if !activities.isEmpty {
                    Section("Recent adventures · Bond \(bondTotal)") {
                        ForEach(activities.reversed(), id: \.eventID) { event in
                            Button {
                                voicePlayer.stop()
                                companionDelivery = nil
                                memoryExposureID = nil
                                recordedMemoryExposureID = nil
                                memoryFeedbackMessage = nil
                                selectedEvent = event
                            } label: {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text("\(event.activityType.capitalized) · \(durationInMinutes(event)) min")
                                    Text("\(sourceLabel(event)) · \(event.endedAt.formatted(date: .abbreviated, time: .shortened))")
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                }

                if !memories.isEmpty {
                    Section("Companion memories on this iPhone") {
                        ForEach(memories.reversed(), id: \.memoryID) { memory in
                            VStack(alignment: .leading, spacing: 6) {
                                Text(memory.content)
                                Text(memoryLabel(memory))
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                                Button("Edit memory") {
                                    editedMemoryContent = memory.content
                                    editingMemory = memory
                                }
                                .buttonStyle(.borderless)
                                .accessibilityIdentifier("editMemory_\(memory.memoryID.uuidString)")
                                Button("Delete memory", role: .destructive) {
                                    delete(memory)
                                }
                                .buttonStyle(.borderless)
                                .accessibilityIdentifier("deleteMemory_\(memory.memoryID.uuidString)")
                                if cloudMemoryGrant?.petID == memory.petID,
                                   canShareToCloud(memory) {
                                    if cloudUploadedMemoryIDs.contains(memory.memoryID) {
                                        Text("Saved in cloud")
                                            .font(.caption)
                                            .foregroundStyle(.secondary)
                                    } else if cloudPendingLocalIDs.contains(memory.memoryID) {
                                        Text("Cloud deletion pending before this can be shared again")
                                            .font(.caption)
                                            .foregroundStyle(.secondary)
                                    } else {
                                        Button("Save this memory to cloud") {
                                            pendingCloudMemory = memory
                                        }
                                        .disabled(!cloudSessionAvailable || cloudUploading)
                                        .accessibilityIdentifier("shareCloudMemory_\(memory.memoryID.uuidString)")
                                    }
                                }
                            }
                        }
                        if let memoryExportText {
                            ShareLink("Export memories", item: memoryExportText)
                                .accessibilityIdentifier("exportMemories")
                            Text("Export shares a copy from this iPhone only when you choose where to send it.")
                                .font(.footnote)
                                .foregroundStyle(.secondary)
                        }
                    }
                }

                if let errorMessage {
                    Section {
                        Text(errorMessage)
                            .foregroundStyle(.red)
                    }
                }
                if let cloudMessage {
                    Section { Text(cloudMessage).accessibilityIdentifier("cloudMemoryStatus") }
                }
            }
            .navigationTitle("Adventure journal")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
            .onAppear(perform: reload)
            .onReceive(Timer.publish(every: 30, on: .main, in: .common).autoconnect()) { _ in
                checkForEncounter()
            }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { reload() }
            }
            .onDisappear { voicePlayer.stop() }
            .onChange(of: soundEnabled) { _, enabled in
                if !enabled { voicePlayer.stop() }
            }
            .sheet(item: $editingMemory) { _ in
                NavigationStack {
                    Form {
                        TextField("Memory", text: $editedMemoryContent, axis: .vertical)
                            .accessibilityIdentifier("memoryEditor")
                        Text(editingMemory?.sourceType == .fictionalEvent
                             ? "This remains a fictional story. Edited text will no longer be used as an automatic story clue."
                             : "The source label remains attached to this memory. Check that your edited text still matches that source.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                    .navigationTitle("Edit memory")
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button("Cancel") { editingMemory = nil }
                        }
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Save") { saveMemoryEdit() }
                                .disabled(editedMemoryContent.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ||
                                          editedMemoryContent.count > 160)
                                .accessibilityIdentifier("saveMemoryEdit")
                        }
                    }
                }
            }
            .sheet(item: $pendingActivityMemory) { draft in
                NavigationStack {
                    Form {
                        Section("Source") {
                            Text(memoryLabel(draft))
                            Text(draft.content)
                        }
                        Text("Save this activity summary as a local memory? You can edit, delete, or export it later.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                    .navigationTitle("Confirm memory")
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button("Cancel") { pendingActivityMemory = nil }
                        }
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Save memory") { saveActivityMemory(draft) }
                                .accessibilityIdentifier("confirmActivityMemory")
                        }
                    }
                }
            }
            .sheet(item: $pendingCloudMemory) { draft in
                NavigationStack {
                    Form {
                        Section("Memory to share") {
                            Text(draft.content)
                            Text(memoryLabel(draft))
                                .font(.footnote)
                        }
                        Text("The linked activity is your report. This sends that report and this selected memory to the cloud service for AI companion responses. The app does not attach HealthKit records or a route; review the text above before sharing.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                    .navigationTitle("Confirm cloud memory")
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button("Cancel") { pendingCloudMemory = nil }
                        }
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Share memory") {
                                pendingCloudMemory = nil
                                Task { await shareCloudMemory(draft) }
                            }
                            .accessibilityIdentifier("confirmCloudMemoryShare")
                        }
                    }
                }
            }
        }
    }

    private func memorySource(for event: ActivityEvent) -> MemorySourceType {
        event.sourceType == .verifiedActivity ? .verifiedActivity : .userReport
    }

    private func memoryLabel(_ memory: BasicMemory) -> String {
        if memory.editedAt != nil {
            switch memory.sourceType {
            case .verifiedActivity: return "Your edit of an Apple Health workout summary"
            case .userReport: return "Your edited report"
            case .fictionalEvent: return "Your edited fictional story"
            }
        }
        switch memory.sourceType {
        case .verifiedActivity: return "Apple Health workout · saved by you"
        case .userReport: return "Your report · saved by you"
        case .fictionalEvent: return "Fictional story · saved by you"
        }
    }

    private func saveActivityMemory(_ draft: BasicMemory) {
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.recordMemory(draft)
            pendingActivityMemory = nil
            reload()
        } catch {
            pendingActivityMemory = nil
            errorMessage = "The activity could not be remembered. Please try again."
        }
    }

    private func durationInMinutes(_ event: ActivityEvent) -> Int {
        Int(event.endedAt.timeIntervalSince(event.startedAt) / 60)
    }

    private func sourceLabel(_ event: ActivityEvent) -> String {
        if hasBothSources(event) { return "Your report + Apple Health workout" }
        if allActivitySources.contains(where: {
            ($0.linkedToEventID ?? $0.eventID) == event.eventID &&
            $0.accompaniedSessionID != nil
        }) { return "Your accompanied outing" }
        return event.sourceType == .verifiedActivity ? "Apple Health workout" : "Your report"
    }

    private func hasBothSources(_ event: ActivityEvent) -> Bool {
        let sources = allActivitySources.filter {
            ($0.linkedToEventID ?? $0.eventID) == event.eventID
        }
        return sources.contains { $0.sourceType == .userReport } &&
            sources.contains { $0.sourceType == .verifiedActivity }
    }

    private func fictionalEncounters(for event: ActivityEvent) -> [OutingEncounter] {
        allActivitySources
            .filter { ($0.linkedToEventID ?? $0.eventID) == event.eventID }
            .flatMap { $0.fictionalEncounters ?? [] }
    }

    private func reload() {
        companionDelivery = nil
        memoryExposureID = nil
        recordedMemoryExposureID = nil
        memoryFeedbackMessage = nil
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            let snapshot = try store.snapshot()
            allActivitySources = snapshot.activityEvents
            activities = Array(snapshot.distinctActivities.sorted { $0.endedAt < $1.endedAt }.suffix(10))
            memories = snapshot.basicMemories
            memoryExportText = try store.exportMemories()
            activeOuting = snapshot.activeOuting
            if let eventID = snapshot.activeOuting?.encounters.last?.id,
               let scheduler = try? AdventureEncounterScheduler.bundled() {
                currentEncounter = scheduler.event(id: eventID)
            } else {
                currentEncounter = nil
            }
            bondTotal = snapshot.growthEvents.filter { $0.metric == "bond" }.reduce(0) { $0 + $1.amount }
            errorMessage = nil
        } catch {
            errorMessage = "Your journal could not be opened. Existing data was kept."
        }
        reloadCloudMemoryStatus()
    }

    private func canRequestCompanion(for event: ActivityEvent) -> Bool {
        event.sourceType == .userReport && cloudSessionAvailable &&
            cloudIntentEventIDs.contains(event.eventID) &&
            cloudMemoryGrant?.petID == event.petID &&
            memories.contains(where: {
                $0.petID == event.petID && $0.sourceRef == event.eventID.uuidString &&
                cloudUploadedMemoryIDs.contains($0.memoryID)
            })
    }

    private func requestCompanion(for event: ActivityEvent) async {
        guard let account = try? CompanionAccountKeychain().load(),
              account.baseURL == CompanionCloudSettingsView.configuredBaseURL else {
            cloudMessage = "Sign in again under Cloud companion settings."
            return
        }
        let requestID = UUID()
        let startedAt = Date()
        let startedUptime = ProcessInfo.processInfo.systemUptime
        requestingCompanion = true
        defer { requestingCompanion = false }
        do {
            let directory = LocalPetStore.defaultDirectory()
            let service = CompanionCloudIntentService(
                petStore: LocalPetStore(directory: directory),
                connectionStore: CompanionCloudConnectionStore(directory: directory),
                memoryStore: CompanionCloudMemoryStore(directory: directory))
            let result = try await service.delivery(for: event.eventID, account: account,
                                                    isActive: { scenePhase == .active })
            guard scenePhase == .active,
                  (selectedEvent ?? savedEvent)?.eventID == event.eventID else { return }
            let outcome: CompanionRequestOutcome
            switch result {
            case .model(.silent), .silent: outcome = .silent
            case .model: outcome = .model
            case .localRecap: outcome = .ruleFallback
            }
            recordCompanionRequest(event: event, requestID: requestID,
                                   startedAt: startedAt, startedUptime: startedUptime,
                                   outcome: outcome)
            memoryExposureID = {
                if case .model(.recall) = result { return UUID() }
                return nil
            }()
            recordedMemoryExposureID = nil
            memoryFeedbackMessage = nil
            companionDelivery = result
            cloudMessage = nil
        } catch {
            guard scenePhase == .active,
                  (selectedEvent ?? savedEvent)?.eventID == event.eventID else { return }
            recordCompanionRequest(event: event, requestID: requestID,
                                   startedAt: startedAt, startedUptime: startedUptime,
                                   outcome: .unavailable)
            companionDelivery = nil
            memoryExposureID = nil
            recordedMemoryExposureID = nil
            cloudMessage = "Companion reflection is unavailable. Your local story is still here."
        }
    }

    private func recordCompanionRequest(event: ActivityEvent, requestID: UUID,
                                        startedAt: Date, startedUptime: TimeInterval,
                                        outcome: CompanionRequestOutcome) {
        guard visitHistoryEnabled else { return }
        let elapsedMs = max(0, (ProcessInfo.processInfo.systemUptime - startedUptime) * 1_000)
        let readyAfterMs = Int(min(elapsedMs.rounded(.up), Double(Int.max)))
        _ = try? LocalVisitStore(directory: LocalPetStore.defaultDirectory())
            .recordCompanionRequest(petID: event.petID, requestID: requestID,
                                    startedAt: startedAt, readyAfterMs: readyAfterMs,
                                    outcome: outcome)
    }

    private func recordDisplayedMemoryReference(_ memory: BasicMemory,
                                                for event: ActivityEvent,
                                                exposureID: UUID) {
        guard visitHistoryEnabled, memoryExposureID == exposureID,
              (selectedEvent ?? savedEvent)?.eventID == event.eventID else { return }
        do {
            let store = LocalVisitStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.recordMemoryReference(
                petID: event.petID, eventID: event.eventID,
                memoryID: memory.memoryID, exposureID: exposureID, at: Date())
            if try store.history()?.memoryReferences?.contains(where: {
                $0.exposureID == exposureID
            }) == true {
                recordedMemoryExposureID = exposureID
            }
        } catch {
            memoryFeedbackMessage = "Local feedback is unavailable right now."
        }
    }

    private func recordMemoryFeedback(_ reason: MemoryReferenceFeedbackReason,
                                      exposureID: UUID, petID: UUID) {
        guard visitHistoryEnabled, recordedMemoryExposureID == exposureID else { return }
        do {
            let recorded = try LocalVisitStore(directory: LocalPetStore.defaultDirectory())
                .recordMemoryFeedback(petID: petID, exposureID: exposureID,
                                      reason: reason)
            if recorded {
                memoryFeedbackMessage = "Recorded on this iPhone."
            } else {
                recordedMemoryExposureID = nil
                memoryFeedbackMessage = "Local feedback is unavailable right now."
            }
        } catch {
            memoryFeedbackMessage = "Local feedback is unavailable right now."
        }
    }

    private func canShareToCloud(_ memory: BasicMemory) -> Bool {
        guard memory.sourceType == .userReport || memory.sourceType == .fictionalEvent,
              let sourceID = UUID(uuidString: memory.sourceRef) else { return false }
        return allActivitySources.contains {
            $0.eventID == sourceID && $0.petID == memory.petID &&
            $0.sourceType == .userReport
        }
    }

    private func reloadCloudMemoryStatus() {
        guard CompanionCloudSettingsView.configuredBaseURL != nil else {
            cloudMemoryGrant = nil
            cloudUploadedMemoryIDs = []
            cloudIntentEventIDs = []
            cloudPendingLocalIDs = []
            cloudSessionAvailable = false
            return
        }
        do {
            let directory = LocalPetStore.defaultDirectory()
            let memoryStore = CompanionCloudMemoryStore(directory: directory)
            cloudMemoryGrant = try memoryStore.activeGrant()
            cloudUploadedMemoryIDs = Set(try memoryStore.uploadedMemoryIDs())
            cloudIntentEventIDs = Set(try memoryStore.uploadedLocalActivityIDs())
            cloudPendingLocalIDs = Set(try memoryStore.pendingLocalMemoryIDs())
            let account = try CompanionAccountKeychain().load()
            if let grant = cloudMemoryGrant,
               let account,
               account.baseURL == CompanionCloudSettingsView.configuredBaseURL {
                cloudSessionAvailable = account.accountID == grant.accountID
            } else {
                cloudSessionAvailable = false
            }
        } catch {
            cloudMemoryGrant = nil
            cloudIntentEventIDs = []
            cloudSessionAvailable = false
            cloudMessage = "Cloud memory status is unavailable. Local memories are still here."
        }
    }

    private func shareCloudMemory(_ memory: BasicMemory) async {
        guard let account = try? CompanionAccountKeychain().load(),
              account.baseURL == CompanionCloudSettingsView.configuredBaseURL else {
            cloudMessage = "Sign in again under Cloud companion settings to share this memory."
            return
        }
        cloudUploading = true
        defer { cloudUploading = false }
        do {
            let directory = LocalPetStore.defaultDirectory()
            let service = CompanionCloudMemorySync(
                client: CompanionCloudClient(),
                petStore: LocalPetStore(directory: directory),
                connectionStore: CompanionCloudConnectionStore(directory: directory),
                memoryStore: CompanionCloudMemoryStore(directory: directory))
            try await service.uploadSelectedMemory(memory.memoryID,
                                                   account: account, confirmedByUser: true)
            reload()
            cloudMessage = "This memory was saved in cloud. You can remove it by editing, deleting, or stopping cloud memory sharing."
        } catch {
            reloadCloudMemoryStatus()
            cloudMessage = "Cloud memory save did not finish. The local memory is safe; any partial cloud copy is queued for deletion."
        }
    }

    private func save() {
        voicePlayer.stop()
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            let identity = try store.createDemoIdentity()
            let endedAt = Date()
            let event = ActivityEvent(
                eventID: draftID, petID: identity.petID, sourceType: .userReport,
                activityType: kind.rawValue,
                startedAt: endedAt.addingTimeInterval(TimeInterval(-durationMinutes * 60)),
                endedAt: endedAt, dedupKey: "manual:\(draftID.uuidString)", consentVersion: 0
            )
            _ = try store.recordManualAdventure(event)
            let snapshot = try store.snapshot()
            savedEvent = snapshot.canonicalActivity(for: draftID)
            selectedEvent = nil
            earnedBond = snapshot.growthEvents.contains {
                $0.sourceActivityID == draftID && $0.metric == "bond"
            }
            allActivitySources = snapshot.activityEvents
            activities = Array(snapshot.distinctActivities.sorted { $0.endedAt < $1.endedAt }.suffix(10))
            memories = snapshot.basicMemories
            memoryExportText = try store.exportMemories()
            activeOuting = snapshot.activeOuting
            bondTotal = snapshot.growthEvents.filter { $0.metric == "bond" }.reduce(0) { $0 + $1.amount }
            errorMessage = nil
        } catch {
            errorMessage = "The activity could not be saved. Please try again."
        }
    }

    private func beginOuting() {
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.createDemoIdentity()
            activeOuting = try store.beginOuting(activityType: outingKind.rawValue)
            currentEncounter = nil
            errorMessage = nil
        } catch {
            errorMessage = "The outing could not be started. Please try again."
        }
    }

    private func checkForEncounter() {
        guard scenePhase == .active, let outing = activeOuting,
              let scheduler = try? AdventureEncounterScheduler.bundled() else { return }
        let elapsed = Int(Date().timeIntervalSince(outing.startedAt))
        guard (0..<24 * 60 * 60).contains(elapsed),
              let event = scheduler.choose(
                sessionID: outing.sessionID, petID: outing.petID,
                activity: outing.activityType, elapsed: elapsed,
                beatIndex: elapsed / 60, history: outing.encounters
              ) else { return }
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            let encounter = OutingEncounter(id: event.id, elapsedSeconds: elapsed,
                                            beatIndex: elapsed / 60)
            if try store.recordOutingEncounter(id: outing.sessionID, encounter: encounter) {
                reload()
            }
        } catch {
            errorMessage = "The imagined encounter could not be saved. Your outing is still active."
        }
    }

    private func finishOuting() {
        guard let outing = activeOuting else { return }
        voicePlayer.stop()
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.finishOuting(id: outing.sessionID)
            let snapshot = try store.snapshot()
            savedEvent = snapshot.canonicalActivity(for: outing.sessionID)
            selectedEvent = nil
            earnedBond = snapshot.growthEvents.contains {
                $0.sourceActivityID == outing.sessionID && $0.metric == "bond"
            }
            reload()
        } catch LocalPetStoreError.invalidOuting {
            errorMessage = "Finish after at least 15 minutes, or cancel this outing. An outing older than 24 hours must be canceled."
        } catch {
            errorMessage = "The outing could not be finished. It is still saved; please try again."
        }
    }

    private func cancelOuting() {
        guard let outing = activeOuting else { return }
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.cancelOuting(id: outing.sessionID)
            reload()
        } catch {
            errorMessage = "The outing could not be canceled. Please try again."
        }
    }

    private func remember(_ event: ActivityEvent, story: AdventureStory) {
        do {
            let memory = BasicMemory(memoryID: UUID(), petID: event.petID,
                                     sourceType: .fictionalEvent,
                                     sourceRef: event.eventID.uuidString,
                                     content: story.fiction, consentVersion: 0,
                                     createdAt: Date())
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.recordMemory(memory)
            reload()
        } catch {
            errorMessage = "The story could not be remembered. Please try again."
        }
    }

    private func delete(_ memory: BasicMemory) {
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.deleteMemory(id: memory.memoryID)
            reload()
            Task {
                await CompanionCloudMemoryStore(
                    directory: LocalPetStore.defaultDirectory()).retryWithStoredSession()
            }
        } catch {
            errorMessage = "The memory could not be deleted. Please try again."
        }
    }

    private func saveMemoryEdit() {
        guard let memory = editingMemory else { return }
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.updateMemory(id: memory.memoryID, content: editedMemoryContent)
            editingMemory = nil
            reload()
            Task {
                await CompanionCloudMemoryStore(
                    directory: LocalPetStore.defaultDirectory()).retryWithStoredSession()
            }
        } catch {
            errorMessage = "The memory could not be updated. Please try again."
        }
    }

    @MainActor
    private func importWorkouts() async {
        guard AppCapabilities.healthImportAvailable() else { return }
        importingWorkouts = true
        defer { importingWorkouts = false }
        do {
            let workouts = try await HealthWorkoutSource().requestAndFetchRecentWorkouts()
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            let identity = try store.createDemoIdentity()
            var imported = 0
            for workout in workouts {
                guard let event = WorkoutNormalizer.event(from: workout, petID: identity.petID) else {
                    continue
                }
                if try store.recordHealthWorkout(event) { imported += 1 }
            }
            reload()
            importMessage = imported > 0
                ? "Imported \(imported) workout records. Matching activities appear once in this journal."
                : "No new readable workouts found. You can still add an activity yourself."
        } catch {
            importMessage = "Workouts could not be read. You can still add an activity yourself."
        }
    }
}
