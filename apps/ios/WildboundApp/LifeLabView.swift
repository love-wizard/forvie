import SwiftUI

struct LifeLabView: View {
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("visitHistoryEnabled") private var visitHistoryEnabled = true
    @State private var showSettings = false
    @State private var showAdventureLog = false
    @State private var showCloudCleanup = false
    @State private var cloudCleanupPending = false
    #if DEBUG
    @State private var showDuskstarPreview = false
    @State private var showForestSpiritV13Preview = ProcessInfo.processInfo.arguments.contains(
        "-forestSpiritV13RunAutoStart"
    ) || ProcessInfo.processInfo.arguments.contains("-forestSpiritV13SkinProbeAutoStart")
        || ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SkinProbeAutoStart")
        || ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SampledSkinProbeAutoStart")
    #endif
    @State private var storageError = false
    @State private var companionDeleted = false
    @State private var activeVisitID: UUID?
    @State private var creature = RealityPetController()
    @StateObject private var tapVoice = PetTapVoiceCoordinator()

    var body: some View {
        ZStack {
            GeometryReader { geometry in
                ZStack {
                background

                Ellipse()
                    .fill(Color.black.opacity(0.34))
                    .frame(width: 205, height: 38)
                    .blur(radius: 19)
                    .position(x: geometry.size.width / 2, y: geometry.size.height * 0.67)
                    .allowsHitTesting(false)

                RealityPetView(controller: creature)
                    .frame(width: geometry.size.width, height: geometry.size.height)
                    .accessibilityLabel("Forest spirit. Touch to pet, or hold and drag to lift.")

                header
                    .frame(width: geometry.size.width)
                    .position(x: geometry.size.width / 2, y: 46)
                    .zIndex(1)

                #if DEBUG
                Button("暮星貘") { showDuskstarPreview = true }
                    .font(.system(size: 12, weight: .semibold))
                    .padding(.horizontal, 12)
                    .padding(.vertical, 7)
                    .background(Color.white.opacity(0.13), in: Capsule())
                    .foregroundStyle(.white)
                    .accessibilityIdentifier("openDuskstarPreview")
                    .position(x: geometry.size.width / 2, y: 150)
                    .zIndex(2)
                Button("森灵跳跃") { showForestSpiritV13Preview = true }
                    .font(.system(size: 12, weight: .semibold))
                    .padding(.horizontal, 12)
                    .padding(.vertical, 7)
                    .background(Color.white.opacity(0.13), in: Capsule())
                    .foregroundStyle(.white)
                    .accessibilityIdentifier("openForestSpiritV13Preview")
                    .position(x: geometry.size.width / 2, y: 188)
                    .zIndex(2)
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritBlinkPreview") {
                    Button("眨眼预览") { creature.playBlinkPreview() }
                        .accessibilityIdentifier("previewForestSpiritBlink")
                        .position(x: geometry.size.width / 2,
                                  y: ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelPreview")
                                      ? 265 : 225)
                        .zIndex(2)
                }
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelPreview") {
                    Button("微笑切换") { creature.toggleMouthPanelPreview() }
                        .accessibilityIdentifier("previewForestSpiritMouthPanel")
                        .position(x: geometry.size.width / 2, y: 225)
                        .zIndex(2)
                }
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritSleepyPreview") {
                    Button("困倦试稿") { creature.playPreview(.sleepy) }
                        .accessibilityIdentifier("previewForestSpiritSleepy")
                        .position(x: geometry.size.width / 2, y: 225)
                        .zIndex(2)
                }
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritGreetBowPreview") {
                    Button("示好鞠躬试稿") { creature.playPreview(.greetBow) }
                        .accessibilityIdentifier("previewForestSpiritGreetBow")
                        .position(x: geometry.size.width / 2, y: 225)
                        .zIndex(2)
                }
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritBodyTapAckPreview") {
                    Button("身体回应试稿") { creature.playPreview(.bodyTapAck) }
                        .accessibilityIdentifier("previewForestSpiritBodyTapAck")
                        .position(x: geometry.size.width / 2, y: 225)
                        .zIndex(2)
                }
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritLookAroundPreview") {
                    Button("环顾新稿") { creature.playPreview(.lookAroundV1) }
                        .accessibilityIdentifier("previewForestSpiritLookAroundV1")
                        .position(x: geometry.size.width / 2, y: 225)
                        .zIndex(2)
                }
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritPawTouchProbe") {
                    Button("爪尖坐标") { creature.reportPawTouchAnchor() }
                        .accessibilityIdentifier("previewPawTouchAnchor")
                        .position(x: geometry.size.width / 2, y: 225)
                        .zIndex(2)
                }
                HStack(spacing: 10) {
                    Text("动作预览")
                        .font(.system(size: 11, weight: .medium))
                        .foregroundStyle(Color.white.opacity(0.7))
                    ForEach(PetPreviewMotion.allCases.filter {
                        $0 != .sleepy && $0 != .greetBow && $0 != .bodyTapAck &&
                        $0 != .lookAroundV1
                    }, id: \.self) { motion in
                        Button(motion.title) { creature.playPreview(motion) }
                            .font(.system(size: 12, weight: .semibold))
                            .padding(.horizontal, 11)
                            .padding(.vertical, 7)
                            .background(Color.white.opacity(0.13), in: Capsule())
                            .accessibilityIdentifier("preview-\(motion.rawValue)")
                    }
                }
                .foregroundStyle(.white)
                .position(x: geometry.size.width / 2, y: 111)
                .zIndex(2)
                #endif

                VStack(spacing: 8) {
                    Text("FOREST 01")
                        .font(.system(size: 11, weight: .semibold, design: .rounded))
                        .tracking(3)
                        .foregroundStyle(Color(red: 0.77, green: 0.79, blue: 0.68))
                    Text("Come closer.")
                        .font(.system(size: 27, weight: .light, design: .serif))
                        .foregroundStyle(.white)
                    Text("Stroke to comfort  ·  Hold to lift")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundStyle(Color.white.opacity(0.66))
                }
                .position(x: geometry.size.width / 2, y: geometry.size.height - 79)
                .allowsHitTesting(false)
                .zIndex(1)

                if let caption = tapVoice.caption {
                    VStack(spacing: 5) {
                        Text(tapVoice.captionHeading)
                            .font(.system(size: 9, weight: .semibold, design: .monospaced))
                            .tracking(1.5)
                            .foregroundStyle(Color.white.opacity(0.7))
                        Text(caption)
                            .font(.system(size: 18, weight: .medium, design: .serif))
                            .foregroundStyle(.white)
                    }
                    .padding(.horizontal, 18)
                    .padding(.vertical, 12)
                    .background(Color.black.opacity(0.48), in: RoundedRectangle(cornerRadius: 16))
                    .position(x: geometry.size.width / 2,
                              y: geometry.size.height * 0.76)
                    .allowsHitTesting(false)
                    .accessibilityElement(children: .combine)
                    .accessibilityIdentifier("petVoiceCaption")
                    .zIndex(2)
                }
                }
                .onAppear {
                    configurePetInteraction()
                    if scenePhase == .active { recordActiveVisit() }
                }
                .onChange(of: scenePhase) { _, phase in
                    if phase != .active {
                        creature.cancelInteraction()
                        tapVoice.stop()
                        activeVisitID = nil
                    } else {
                        updateFeedback()
                        recordActiveVisit()
                    }
                }
                .onDisappear {
                    creature.onPoke = nil
                    tapVoice.stop()
                }
            }
            .allowsHitTesting(!companionDeleted)
            .accessibilityHidden(companionDeleted)

            if companionDeleted {
                background
                    .zIndex(10)
                VStack(spacing: 18) {
                    Text("Companion data deleted")
                        .font(.system(size: 25, weight: .light, design: .serif))
                        .accessibilityIdentifier("companionDeletedTitle")
                    Text("Your pet, adventures, memories, visit history, and widget snapshot were removed from this iPhone.")
                        .multilineTextAlignment(.center)
                        .foregroundStyle(.secondary)
                    Button("Start a new companion", action: startNewCompanion)
                        .buttonStyle(.borderedProminent)
                        .accessibilityIdentifier("startNewCompanion")
                    if cloudCleanupPending,
                       CompanionCloudSettingsView.configuredBaseURL != nil {
                        Button("Finish cloud deletion") { showCloudCleanup = true }
                            .accessibilityIdentifier("finishCloudDeletion")
                    }
                }
                .padding(32)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color(red: 0.08, green: 0.09, blue: 0.10))
                .zIndex(11)
            }

        }
        .preferredColorScheme(.dark)
        .sheet(isPresented: $showSettings) {
            LifeLabSettingsView(onChange: updateFeedback,
                                onVisitHistoryChange: updateVisitHistory,
                                onDelete: deleteCompanionData) {
                showSettings = false
            }
        }
        .sheet(isPresented: $showAdventureLog) {
            AdventureLogView()
        }
        .sheet(isPresented: $showCloudCleanup) {
            if let url = CompanionCloudSettingsView.configuredBaseURL {
                NavigationStack { CompanionCloudSettingsView(baseURL: url) }
            }
        }
        .onChange(of: showCloudCleanup) { _, visible in
            if !visible { refreshCloudCleanupStatus() }
        }
        #if DEBUG
        .fullScreenCover(isPresented: $showDuskstarPreview) {
            DuskstarPreviewView()
        }
        .fullScreenCover(isPresented: $showForestSpiritV13Preview) {
            ForestSpiritV13PreviewView()
        }
        #endif
        .onOpenURL { url in
            if url == WidgetSnapshot.openURL {
                showAdventureLog = false
            }
        }
        .alert("Companion data unavailable", isPresented: $storageError) {
            Button("OK", role: .cancel) { }
        } message: {
            Text("Your companion data could not be opened. Existing data was kept; please try again later.")
        }
    }

    private var background: some View {
        ZStack {
            LinearGradient(
                colors: [Color(red: 0.055, green: 0.13, blue: 0.15),
                         Color(red: 0.10, green: 0.22, blue: 0.20),
                         Color(red: 0.22, green: 0.27, blue: 0.22)],
                startPoint: .top, endPoint: .bottom
            )
            Circle()
                .fill(Color(red: 0.71, green: 0.66, blue: 0.39).opacity(0.12))
                .frame(width: 410, height: 410)
                .blur(radius: 90)
                .offset(x: -90, y: -100)
            VStack {
                Spacer()
                Ellipse()
                    .fill(Color(red: 0.67, green: 0.61, blue: 0.42).opacity(0.18))
                    .frame(width: 480, height: 145)
                    .blur(radius: 35)
                    .offset(y: 30)
            }
        }
        .ignoresSafeArea()
    }

    private var header: some View {
        HStack {
            VStack(alignment: .leading, spacing: 4) {
                Text("WILDBOUND")
                    .font(.system(size: 15, weight: .semibold, design: .rounded))
                    .tracking(3.5)
                Text("LIFE LAB / 001")
                    .font(.system(size: 9, weight: .medium, design: .monospaced))
                    .tracking(2.2)
                    .foregroundStyle(Color.white.opacity(0.58))
            }
            Spacer()
            Button {
                showAdventureLog = true
            } label: {
                Image(systemName: "figure.walk")
                    .font(.system(size: 18, weight: .light))
                    .frame(width: 44, height: 44)
                    .background(Color.white.opacity(0.09), in: Circle())
            }
            .accessibilityLabel("Adventure journal")
            Button {
                showSettings = true
            } label: {
                Image(systemName: "slider.horizontal.3")
                    .font(.system(size: 18, weight: .light))
                    .frame(width: 44, height: 44)
                    .background(Color.white.opacity(0.09), in: Circle())
            }
            .accessibilityLabel("Settings")
        }
        .foregroundStyle(.white)
        .padding(.horizontal, 28)
        .padding(.top, 20)
    }

    private func updateFeedback() {
        let defaults = UserDefaults.standard
        SensoryFeedback.shared.soundEnabled = defaults.object(forKey: "soundEnabled") as? Bool ?? true
        if !SensoryFeedback.shared.soundEnabled { tapVoice.stop() }
        SensoryFeedback.shared.hapticsEnabled = defaults.object(forKey: "hapticsEnabled") as? Bool ?? true
        creature.reduceMotion = UIAccessibility.isReduceMotionEnabled
    }

    private func configurePetInteraction() {
        let voice = tapVoice
        creature.onPoke = { zone in
            guard UIApplication.shared.applicationState == .active else { return }
            let enabled = UserDefaults.standard.object(forKey: "soundEnabled") as? Bool ?? true
            if voice.handleTap(in: zone, soundEnabled: enabled) {
                recordManualVoiceStop()
            }
        }
        updateFeedback()
    }

    private func recordManualVoiceStop() {
        guard visitHistoryEnabled else { return }
        let directory = LocalPetStore.defaultDirectory()
        guard let petID = try? LocalPetStore(directory: directory).snapshot().identity?.petID
        else { return }
        _ = try? LocalVisitStore(directory: directory).recordManualVoiceStop(petID: petID)
    }

    private func recordActiveVisit(historyEnabled: Bool? = nil) {
        Task {
            let connection = CompanionCloudConnectionStore(
                directory: LocalPetStore.defaultDirectory())
            await connection.retryWithStoredSession()
            await CompanionCloudMemoryStore(
                directory: LocalPetStore.defaultDirectory()).retryWithStoredSession()
            refreshCloudCleanupStatus()
        }
        guard activeVisitID == nil else { return }
        do {
            let directory = LocalPetStore.defaultDirectory()
            let petStore = LocalPetStore(directory: directory)
            if petStore.isCompanionDeleted() {
                _ = try petStore.snapshot()
                companionDeleted = true
                return
            }
            let isNewPet = try petStore.snapshot().identity == nil
            let identity = try petStore.createDemoIdentity()
            let sessionID = UUID()
            if historyEnabled ?? visitHistoryEnabled {
                try LocalVisitStore(directory: directory).record(
                    petID: identity.petID, sessionID: sessionID, at: Date(), isNewPet: isNewPet
                )
            } else {
                try LocalVisitStore(directory: directory).deleteHistory()
            }
            activeVisitID = sessionID
        } catch {
            storageError = true
        }
    }

    private func updateVisitHistory(_ enabled: Bool) {
        activeVisitID = nil
        if enabled {
            // A change in Settings is an explicit foreground interaction.
            // The parent scene can briefly report inactive while the sheet is
            // presented, but enabling history still needs its first visit.
            recordActiveVisit(historyEnabled: true)
        } else {
            do {
                try LocalVisitStore(directory: LocalPetStore.defaultDirectory())
                    .deleteHistory()
            } catch {
                storageError = true
            }
        }
    }

    private func deleteCompanionData() throws {
        let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
        try store.deleteAllLocalData()
        activeVisitID = nil
        creature.cancelInteraction()
        creature.onPoke = nil
        tapVoice.stop()
        showAdventureLog = false
        companionDeleted = true
        showSettings = false
        refreshCloudCleanupStatus()
        Task {
            let connection = CompanionCloudConnectionStore(
                directory: LocalPetStore.defaultDirectory())
            await connection.retryWithStoredSession()
            refreshCloudCleanupStatus()
        }
    }

    private func refreshCloudCleanupStatus() {
        cloudCleanupPending = (try? CompanionCloudConnectionStore(
            directory: LocalPetStore.defaultDirectory()).pendingDeletions().isEmpty) == false
    }

    private func startNewCompanion() {
        do {
            let directory = LocalPetStore.defaultDirectory()
            let identity = try LocalPetStore(directory: directory).startNewCompanion()
            activeVisitID = nil
            companionDeleted = false
            if visitHistoryEnabled {
                let sessionID = UUID()
                try LocalVisitStore(directory: directory).record(
                    petID: identity.petID, sessionID: sessionID, at: Date(), isNewPet: true)
                activeVisitID = sessionID
            }
            configurePetInteraction()
        } catch {
            storageError = true
        }
    }
}

private struct LifeLabSettingsView: View {
    @AppStorage("soundEnabled") private var soundEnabled = true
    @AppStorage("hapticsEnabled") private var hapticsEnabled = true
    @AppStorage("visitHistoryEnabled") private var visitHistoryEnabled = true
    @State private var selectedTone: CompanionTone = .quiet
    @State private var selectedInitiative: CompanionInitiative = .quiet
    @State private var personaVersion = 1
    @State private var personaError = false
    @State private var hasCloudConnection = false
    @State private var showDeleteConfirmation = false
    @State private var deleteError = false
    @State private var pilotSummaryJSON: String?
    let onChange: () -> Void
    let onVisitHistoryChange: (Bool) -> Void
    let onDelete: () throws -> Void
    let onDone: () -> Void

    var body: some View {
        NavigationStack {
            Form {
                Toggle("Sound", isOn: $soundEnabled)
                Text("Sound controls interaction effects and companion voice.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                Toggle("Haptics", isOn: $hapticsEnabled)
                Section("Companion") {
                    Picker("Companion tone", selection: $selectedTone) {
                        ForEach(CompanionTone.allCases, id: \.self) { tone in
                            Text(tone.title).tag(tone)
                        }
                    }
                    .pickerStyle(.segmented)
                    .accessibilityIdentifier("personaTonePicker")
                    Text("Quiet is the default. This preference shapes future companion responses; it does not change your pet's identity or rewards.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                    Text("Persona version \(personaVersion)")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                    Button("Reset companion tone") { resetPersona() }
                        .disabled(selectedTone == .quiet)
                        .accessibilityIdentifier("resetPersonaButton")
                    Picker("Companion initiative", selection: $selectedInitiative) {
                        ForEach(CompanionInitiative.allCases, id: \.self) { level in
                            Text(level.title).tag(level)
                        }
                    }
                    .pickerStyle(.segmented)
                    .accessibilityIdentifier("companionInitiativePicker")
                    Text("Quiet is the default. Future proactive messages require notification permission and pause at night, during risky activities, and while you interact with your pet.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
                Section("Privacy") {
                    Toggle("Keep local visit history", isOn: $visitHistoryEnabled)
                        .accessibilityIdentifier("visitHistoryToggle")
                    Text("Visit dates, manual voice stop count, companion request wait times, and any memory-reference feedback stay on this iPhone. Turning this off deletes them; your pet and adventures stay.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                    if let pilotSummaryJSON, visitHistoryEnabled {
                        ShareLink(item: pilotSummaryJSON) {
                            Label("Export local pilot summary", systemImage: "square.and.arrow.up")
                        }
                        .accessibilityIdentifier("exportPilotSummary")
                        Text("Shares only a pet alias, UTC dates, visit and manual voice stop counts, and return-window results. Request wait times, memory-reference feedback, and activity details are not included.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                    Button("Delete companion and its data", role: .destructive) {
                        showDeleteConfirmation = true
                    }
                    .accessibilityIdentifier("deleteCompanionData")
                }
                if let cloudURL = CompanionCloudSettingsView.configuredBaseURL {
                    Section("Cloud companion") {
                        NavigationLink("Save companion across devices") {
                            CompanionCloudSettingsView(baseURL: cloudURL)
                        }
                        .accessibilityIdentifier("openCloudCompanion")
                        Text("Apple sign-in and cloud storage are optional. Activity and memory sharing require separate choices.")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }
                Section {
                    Text("A small forest spirit, waiting to meet you.")
                        .foregroundStyle(.secondary)
                }
            }
            .navigationTitle("Life Lab")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done", action: onDone)
                }
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color(red: 0.08, green: 0.09, blue: 0.10).ignoresSafeArea())
        .onChange(of: soundEnabled) { _, _ in onChange() }
        .onChange(of: hapticsEnabled) { _, _ in onChange() }
        .onAppear { loadPersona() }
        .onChange(of: selectedTone) { _, tone in savePersona(tone) }
        .onChange(of: selectedInitiative) { _, level in saveInitiative(level) }
        .onChange(of: visitHistoryEnabled) { _, enabled in
            onVisitHistoryChange(enabled)
            pilotSummaryJSON = enabled ? loadPilotSummary() : nil
        }
        .alert("Companion preference unavailable", isPresented: $personaError) {
            Button("OK", role: .cancel) { }
        } message: {
            Text("Your companion data could not be updated. Existing data was kept.")
        }
        .confirmationDialog("Delete all companion data on this iPhone?",
                            isPresented: $showDeleteConfirmation,
                            titleVisibility: .visible) {
            Button("Delete companion data", role: .destructive) {
                do { try onDelete() } catch { deleteError = true }
            }
        } message: {
            Text(hasCloudConnection
                 ? "This removes the pet, adventures, memories, visit history, and widget snapshot from this iPhone. It also requests deletion of this pet's cloud data; if offline, the app retries when you return. You can start a new companion afterward."
                 : "This removes the pet, adventures, memories, visit history, and widget snapshot from this iPhone. You can start a new companion afterward.")
        }
        .alert("Could not delete companion data", isPresented: $deleteError) {
            Button("OK", role: .cancel) { }
        } message: {
            Text("Deletion could not finish. Please try again. The app will not restore old pet data while deletion is pending.")
        }
    }

    private func loadPersona() {
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            _ = try store.createDemoIdentity()
            let persona = try store.snapshot().persona
            hasCloudConnection = try CompanionCloudConnectionStore(
                directory: LocalPetStore.defaultDirectory()).activeClaim() != nil
            selectedTone = persona?.tonePreference ?? .quiet
            selectedInitiative = persona?.initiativePreference ?? .quiet
            personaVersion = persona?.version ?? 1
            pilotSummaryJSON = visitHistoryEnabled ? loadPilotSummary() : nil
        } catch {
            personaError = true
        }
    }

    private func savePersona(_ tone: CompanionTone) {
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            try store.setPersonaTone(tone)
            personaVersion = try store.snapshot().persona?.version ?? 1
        } catch {
            personaError = true
            loadPersona()
        }
    }

    private func resetPersona() {
        selectedTone = .quiet
    }

    private func saveInitiative(_ level: CompanionInitiative) {
        do {
            let store = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            try store.setCompanionInitiative(level)
            personaVersion = try store.snapshot().persona?.version ?? 1
        } catch {
            personaError = true
            loadPersona()
        }
    }

    private func loadPilotSummary() -> String? {
        guard let history = try? LocalVisitStore(
            directory: LocalPetStore.defaultDirectory()).history() else { return nil }
        return try? history.pilotSummary(asOf: Date()).json()
    }
}
