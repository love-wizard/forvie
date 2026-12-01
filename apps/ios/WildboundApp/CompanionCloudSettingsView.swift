import AuthenticationServices
import SwiftUI

struct CompanionCloudSettingsView: View {
    static var configuredBaseURL: URL? {
        guard let raw = Bundle.main.object(forInfoDictionaryKey: "WildboundCloudBaseURL")
                as? String,
              let url = URL(string: raw),
              (try? CompanionAppleAuthClient(baseURL: url)) != nil else { return nil }
        return url
    }

    let baseURL: URL
    @State private var challenge: CompanionAppleChallenge?
    @State private var challengeFetchedAt: Date?
    @State private var pendingChallenge: CompanionAppleChallenge?
    @State private var account: CompanionAccountSession?
    @State private var accountDeletionPending = false
    @State private var cloudPetPreview: CompanionCloudPetSnapshot?
    @State private var canRestoreCloudPet = false
    @State private var cloudMemoryPreview: CompanionCloudMemoryBundle?
    @State private var activeClaim: CompanionCloudConnectionStore.Claim?
    @State private var pendingDeletionCount = 0
    @State private var memoryGrant: CompanionCloudMemoryStore.Grant?
    @State private var memoryRevocationPending = false
    @State private var localPetExists = true
    @State private var busy = false
    @State private var showSyncConfirmation = false
    @State private var showWithdrawalConfirmation = false
    @State private var showMemoryGrantConfirmation = false
    @State private var showMemoryWithdrawalConfirmation = false
    @State private var showAccountDeletionConfirmation = false
    @State private var showCloudRestoreConfirmation = false
    @State private var showMemoryImportConfirmation = false
    @State private var message: String?

    var body: some View {
        Form {
            Section("Apple account") {
                if let account {
                    Text("Signed in until \(account.expiresAt.formatted(date: .abbreviated, time: .omitted))")
                }
                if challenge != nil && !challengeIsStale {
                    SignInWithAppleButton(.signIn) { request in
                        pendingChallenge = challenge
                        request.nonce = challenge?.nonce
                    } onCompletion: { result in
                        Task { await finishSignIn(result) }
                    }
                    .frame(height: 48)
                    .disabled(busy)
                    .accessibilityIdentifier("cloudAppleSignIn")
                } else {
                    Button(account == nil ? "Prepare Apple sign-in" : "Sign in again") {
                        Task { await prepareChallenge() }
                    }
                    .disabled(busy)
                }
                Text("Your Apple identity is verified by the service. The Apple identity token is not stored on this iPhone.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                if accountDeletionPending {
                    Text("Cloud account deletion is pending. Your local companion and journal remain on this iPhone.")
                    Button("Retry cloud account deletion", role: .destructive) {
                        Task { await deleteCloudAccount() }
                    }
                    .disabled(account == nil || busy)
                    .accessibilityIdentifier("retryCloudAccountDeletion")
                } else if account != nil {
                    Button("Find cloud companion") {
                        Task { await findCloudPet() }
                    }
                    .disabled(busy)
                    .accessibilityIdentifier("findCloudCompanion")
                    Button("Delete cloud account", role: .destructive) {
                        showAccountDeletionConfirmation = true
                    }
                    .disabled(busy)
                    .accessibilityIdentifier("deleteCloudAccount")
                }
            }
            if let cloudPetPreview {
                Section("Cloud recovery") {
                    Text("Cloud pet \(cloudPetPreview.identity.petID.uuidString.prefix(8)) · \(cloudPetPreview.persona?.tonePreference.title ?? "Quiet") tone")
                    if canRestoreCloudPet {
                        Button("Restore cloud pet identity and tone") {
                            showCloudRestoreConfirmation = true
                        }
                        .disabled(busy || accountDeletionPending)
                        .accessibilityIdentifier("restoreCloudCompanion")
                    } else {
                        Text("This iPhone already has companion data or a pending cloud deletion. Export or finish that work before restoring another identity.")
                            .font(.footnote)
                    }
                    Text("This step restores identity and tone. Shared memories can be imported separately below; unshared activities, growth, and local memories stay on their original device.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
            }
            Section("Companion backup") {
                if !localPetExists {
                    Text("This iPhone's companion has been deleted.")
                } else if let activeClaim {
                    Text("Pet identity \(activeClaim.petID.uuidString.prefix(8)) is connected.")
                } else if pendingDeletionCount > 0 {
                    Text("Cloud deletion is pending. Your pet stays on this iPhone.")
                } else {
                    Text("Your companion stays on this iPhone until you confirm cloud storage.")
                }
                if localPetExists {
                    Button(activeClaim == nil ? "Save pet identity and tone" : "Retry saving identity and tone") {
                        showSyncConfirmation = true
                    }
                    .disabled(account == nil || busy || accountDeletionPending || pendingDeletionCount > 0)
                    .accessibilityIdentifier("confirmCloudIdentitySync")
                }
                if activeClaim != nil {
                    Button("Remove cloud copy", role: .destructive) {
                        showWithdrawalConfirmation = true
                    }
                    .disabled(busy || accountDeletionPending)
                    .accessibilityIdentifier("removeCloudCompanion")
                }
                if pendingDeletionCount > 0 {
                    Button("Retry cloud deletion") { Task { await retryCloudDeletion() } }
                        .disabled(account == nil || busy || accountDeletionPending)
                        .accessibilityIdentifier("retryCloudDeletion")
                }
                Text("This action sends only pet identity and tone. Activity and memory sharing require separate choices; raw health data stays local.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            if localPetExists, activeClaim != nil {
                Section("Cloud memories") {
                    if let memoryGrant {
                        Text("Memory sharing enabled · consent version \(memoryGrant.consentVersion)")
                        Button("Stop cloud memory sharing", role: .destructive) {
                            showMemoryWithdrawalConfirmation = true
                        }
                        .disabled(busy || accountDeletionPending)
                        .accessibilityIdentifier("withdrawCloudMemoryConsent")
                    } else if memoryRevocationPending {
                        Text("Memory deletion is pending. Local memories are unchanged.")
                        Button("Retry memory deletion") {
                            Task { await retryMemoryWithdrawal() }
                        }
                        .disabled(account == nil || busy || accountDeletionPending)
                        .accessibilityIdentifier("retryCloudMemoryWithdrawal")
                    } else {
                        Button("Enable selected cloud memories") {
                            showMemoryGrantConfirmation = true
                        }
                        .disabled(account == nil || busy || accountDeletionPending)
                        .accessibilityIdentifier("grantCloudMemoryConsent")
                    }
                    if !memoryRevocationPending {
                        Button("Find shared cloud memories") {
                            Task { await findSharedMemories() }
                        }
                        .disabled(account == nil || busy || accountDeletionPending)
                        .accessibilityIdentifier("findSharedCloudMemories")
                    }
                    if let cloudMemoryPreview, !memoryRevocationPending {
                        Text("\(cloudMemoryPreview.memories.count) shared memories found with their self-reported source activities.")
                        Button("Import shared memories") {
                            showMemoryImportConfirmation = true
                        }
                        .disabled(busy || accountDeletionPending)
                        .accessibilityIdentifier("importSharedCloudMemories")
                    }
                    Text("Only memories you later choose in the journal and their linked self-reported activities are uploaded. The service may use them for AI companion responses. You can stop sharing and delete those cloud copies here; local records stay on this iPhone.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
            }
            if let message {
                Section { Text(message).accessibilityIdentifier("cloudStatusMessage") }
            }
        }
        .navigationTitle("Cloud companion")
        .task { await loadState() }
        .confirmationDialog("Save this companion to the cloud?",
                            isPresented: $showSyncConfirmation) {
            Button("Save pet identity and tone") { Task { await saveCompanion() } }
        } message: {
            Text("This sends only your pet identity and current tone. Activity and memory sharing are separate choices.")
        }
        .confirmationDialog("Remove this companion's cloud copy?",
                            isPresented: $showWithdrawalConfirmation) {
            Button("Remove cloud copy", role: .destructive) {
                Task { await withdrawCloudSync() }
            }
        } message: {
            Text("All data for this pet stored by the cloud service will be deleted. Your pet and its data stay on this iPhone. If offline, deletion will retry later.")
        }
        .confirmationDialog("Enable cloud memory sharing?",
                            isPresented: $showMemoryGrantConfirmation) {
            Button("Enable selected memories") { Task { await grantMemoryConsent() } }
        } message: {
            Text("No memory uploads now. You choose each memory in the journal before it is sent for storage and AI companion responses.")
        }
        .confirmationDialog("Stop cloud memory sharing?",
                            isPresented: $showMemoryWithdrawalConfirmation) {
            Button("Delete cloud memories", role: .destructive) {
                Task { await withdrawMemoryConsent() }
            }
        } message: {
            Text("Shared memories and their linked activity reports will be deleted from the cloud. Local copies remain. If offline, deletion will retry later.")
        }
        .confirmationDialog("Delete your cloud account?",
                            isPresented: $showAccountDeletionConfirmation) {
            Button("Delete cloud account", role: .destructive) {
                Task { await deleteCloudAccount() }
            }
        } message: {
            Text("The service will erase this account's cloud pet, activities, memories, and sessions. Your local companion and journal remain on this iPhone. If the request fails, you can retry here.")
        }
        .confirmationDialog("Restore this cloud companion?",
                            isPresented: $showCloudRestoreConfirmation) {
            Button("Restore identity and tone") {
                Task { await restoreCloudPet() }
            }
        } message: {
            Text("This replaces only an untouched local Demo companion. You can import separately shared memories afterward; unshared history and growth remain on the original device.")
        }
        .confirmationDialog("Import shared memories to this iPhone?",
                            isPresented: $showMemoryImportConfirmation) {
            Button("Import shared memories") {
                Task { await importSharedMemories() }
            }
        } message: {
            Text("This saves the selected cloud memories and their self-reported source activities locally, without adding growth or rewards. Cloud memory access for companion responses stays enabled until you stop sharing.")
        }
    }

    private var challengeIsStale: Bool {
        guard let challengeFetchedAt else { return true }
        return Date().timeIntervalSince(challengeFetchedAt) >= 240
    }

    private func loadState() async {
        do {
            let deletion = CompanionAccountDeletionStore(
                directory: LocalPetStore.defaultDirectory())
            try deletion.finishAcknowledgedDeletion()
            accountDeletionPending = try deletion.pending() != nil
            account = try CompanionAccountKeychain().load()
            cloudPetPreview = nil
            canRestoreCloudPet = false
            cloudMemoryPreview = nil
            let petStore = LocalPetStore(directory: LocalPetStore.defaultDirectory())
            let snapshot = try petStore.snapshot()
            localPetExists = !petStore.isCompanionDeleted() && snapshot.identity != nil
            activeClaim = try CompanionCloudConnectionStore(
                directory: LocalPetStore.defaultDirectory()).activeClaim()
            pendingDeletionCount = try CompanionCloudConnectionStore(
                directory: LocalPetStore.defaultDirectory()).pendingDeletions().count
            let memory = CompanionCloudMemoryStore(
                directory: LocalPetStore.defaultDirectory())
            memoryGrant = try memory.activeGrant()
            memoryRevocationPending = try memory.pendingRevoke() != nil
        } catch {
            message = "Could not read the saved cloud connection. Try again later."
        }
    }

    private func prepareChallenge() async {
        busy = true
        defer { busy = false }
        do {
            challenge = try await CompanionAppleAuthClient(baseURL: baseURL).fetchChallenge()
            challengeFetchedAt = Date()
            message = nil
        } catch {
            challenge = nil
            message = "Could not contact the cloud service. Check your connection and retry."
        }
    }

    private func finishSignIn(_ result: Result<ASAuthorization, Error>) async {
        guard let pendingChallenge else { return }
        self.pendingChallenge = nil
        challenge = nil // A challenge is single-use, including a failed exchange.
        guard case let .success(authorization) = result,
              let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
              let token = credential.identityToken else {
            message = "Apple sign-in was not completed. Prepare a new sign-in to retry."
            return
        }
        busy = true
        defer { busy = false }
        do {
            let session = try await CompanionAppleAuthClient(baseURL: baseURL)
                .exchange(identityToken: token, challenge: pendingChallenge)
            if let deletion = try CompanionAccountDeletionStore(
                directory: LocalPetStore.defaultDirectory()).pending(),
               deletion.accountID != session.accountID {
                message = "Use the Apple account that requested deletion to retry it."
                return
            }
            try CompanionAccountKeychain().save(session)
            account = session
            cloudPetPreview = nil
            canRestoreCloudPet = false
            cloudMemoryPreview = nil
            message = accountDeletionPending
                ? "Signed in. Retry cloud account deletion to finish."
                : "Signed in. Your companion is still local until you confirm cloud storage."
        } catch {
            message = "Could not finish sign-in. Prepare a new sign-in to retry."
        }
    }

    private func saveCompanion() async {
        guard let account else { return }
        busy = true
        defer { busy = false }
        do {
            let directory = LocalPetStore.defaultDirectory()
            let connection = CompanionCloudConnectionStore(directory: directory)
            let onboarding = CompanionCloudOnboarding(
                auth: try CompanionAppleAuthClient(baseURL: baseURL),
                cloud: CompanionCloudClient(),
                petStore: LocalPetStore(directory: directory),
                connectionStore: connection)
            try await onboarding.saveIdentityAndPersona(account: account,
                                                        confirmedByUser: true)
            activeClaim = try connection.activeClaim()
            message = "Pet identity and tone saved. Activity and memories remain on this iPhone."
        } catch {
            message = "Cloud save did not finish. Your local companion is safe; retry when connected."
        }
    }

    private func findCloudPet() async {
        guard let account, !busy, !accountDeletionPending else { return }
        busy = true
        defer { busy = false }
        do {
            let preview = try await CompanionAppleAuthClient(baseURL: baseURL)
                .fetchCloudPet(account: account)
            cloudPetPreview = preview
            canRestoreCloudPet = try LocalPetStore(
                directory: LocalPetStore.defaultDirectory()).canRestoreCloudPet(preview)
            message = canRestoreCloudPet
                ? "Cloud companion found. Confirm to restore its identity and tone."
                : "Cloud companion found, but this iPhone has data that cannot be replaced safely."
        } catch CompanionAuthError.httpStatus(404) {
            cloudPetPreview = nil
            canRestoreCloudPet = false
            message = "No complete cloud companion is saved under this Apple account."
        } catch {
            cloudPetPreview = nil
            canRestoreCloudPet = false
            message = "Could not read cloud companion. Check your connection and retry."
        }
    }

    private func restoreCloudPet() async {
        guard let account, let preview = cloudPetPreview,
              canRestoreCloudPet, !busy else { return }
        busy = true
        defer { busy = false }
        do {
            let directory = LocalPetStore.defaultDirectory()
            let petStore = LocalPetStore(directory: directory)
            let connection = CompanionCloudConnectionStore(directory: directory)
            try petStore.restoreCloudPet(preview)
            try connection.recordAcceptedClaim(.init(
                accountID: account.accountID, petID: preview.identity.petID,
                syncConsentVersion: preview.syncConsentVersion))
            await loadState()
            message = "Cloud pet identity and tone restored. Shared memories can be imported separately."
        } catch {
            message = "Could not finish cloud recovery. Your local data was not replaced unless the cloud pet identity was saved; retry to finish connecting it."
        }
    }

    private func findSharedMemories() async {
        guard let account, let claim = activeClaim,
              claim.accountID == account.accountID,
              !busy, !accountDeletionPending else { return }
        busy = true
        defer { busy = false }
        do {
            let bundle = try await CompanionAppleAuthClient(baseURL: baseURL)
                .fetchSharedMemories(account: account)
            guard bundle.petID == claim.petID,
                  bundle.activities.allSatisfy({
                      $0.consentVersion == claim.syncConsentVersion
                  }) else {
                throw CompanionCloudMemoryError.accountMismatch
            }
            cloudMemoryPreview = bundle.memories.isEmpty ? nil : bundle
            message = bundle.memories.isEmpty
                ? "No shared cloud memories are available to import."
                : "Shared memories found. Review the import confirmation before saving them here."
        } catch CompanionAuthError.httpStatus(404) {
            cloudMemoryPreview = nil
            message = "Cloud memory sharing is not active for this companion."
        } catch {
            cloudMemoryPreview = nil
            message = "Could not read shared memories. Check your connection and retry."
        }
    }

    private func importSharedMemories() async {
        guard let account, let claim = activeClaim,
              let preview = cloudMemoryPreview,
              claim.accountID == account.accountID,
              !busy, !accountDeletionPending else { return }
        busy = true
        defer { busy = false }
        do {
            let latest = try await CompanionAppleAuthClient(baseURL: baseURL)
                .fetchSharedMemories(account: account)
            guard latest == preview, latest.petID == claim.petID,
                  latest.activities.allSatisfy({
                      $0.consentVersion == claim.syncConsentVersion
                  }) else {
                cloudMemoryPreview = nil
                message = "Shared memories changed. Find them again before importing."
                return
            }
            let directory = LocalPetStore.defaultDirectory()
            let petStore = LocalPetStore(directory: directory)
            let imported = try petStore.importSharedCloudMemories(
                latest, confirmedByUser: true)
            try CompanionCloudMemoryStore(directory: directory).acceptRecoveredBundle(
                latest, accountID: account.accountID, confirmedByUser: true,
                petStore: petStore)
            await loadState()
            message = "Imported \(imported) shared memories with their sources. No growth was added."
        } catch {
            message = "Import did not finish. Local records already saved are kept; retry to finish linking them to the cloud."
        }
    }

    private func deleteCloudAccount() async {
        guard let account, !busy else { return }
        busy = true
        defer { busy = false }
        do {
            let directory = LocalPetStore.defaultDirectory()
            try await CompanionAccountDeletionStore(directory: directory).delete(
                account: account) { session in
                try await CompanionAppleAuthClient(baseURL: baseURL)
                    .deleteAccount(confirmedByUser: true, account: session)
            }
            await loadState()
            message = "Cloud account deleted. Your local companion and journal remain on this iPhone."
        } catch CompanionAccountDeletionError.accountMismatch {
            message = "Sign in with the Apple account that requested deletion."
        } catch {
            accountDeletionPending = (try? CompanionAccountDeletionStore(
                directory: LocalPetStore.defaultDirectory()).pending()) != nil
            message = accountDeletionPending
                ? "Cloud account deletion is pending. Check your connection and retry."
                : "Could not prepare cloud account deletion. Try again later."
        }
    }

    private func withdrawCloudSync() async {
        busy = true
        defer { busy = false }
        do {
            let connection = CompanionCloudConnectionStore(
                directory: LocalPetStore.defaultDirectory())
            try connection.withdrawCloudSync()
            activeClaim = nil
            memoryGrant = nil
            cloudMemoryPreview = nil
            pendingDeletionCount = try connection.pendingDeletions().count
            message = "Cloud deletion is queued. Your pet remains on this iPhone."
            await performCloudDeletion()
        } catch {
            message = "Could not queue cloud deletion. No local pet data was changed."
        }
    }

    private func retryCloudDeletion() async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        await performCloudDeletion()
    }

    private func performCloudDeletion() async {
        guard let account else { return }
        let connection = CompanionCloudConnectionStore(
            directory: LocalPetStore.defaultDirectory())
        do {
            let client = CompanionCloudClient()
            _ = try await connection.retryPendingDeletion(account: account) { petID, access in
                try await client.deletePetSync(for: petID, access: access)
            }
            pendingDeletionCount = try connection.pendingDeletions().count
            if pendingDeletionCount == 0 {
                memoryGrant = nil
                memoryRevocationPending = false
                message = "Cloud copy removed. Your pet remains on this iPhone."
            }
        } catch CompanionCloudConnectionError.accountMismatch {
            message = "Sign in with the Apple account that saved this pet to finish cloud deletion."
        } catch {
            message = "Cloud deletion is still pending. It will retry when you return online."
        }
    }

    private func grantMemoryConsent() async {
        guard let account, let claim = activeClaim else { return }
        busy = true
        defer { busy = false }
        do {
            let store = CompanionCloudMemoryStore(
                directory: LocalPetStore.defaultDirectory())
            let snapshot = try LocalPetStore(
                directory: LocalPetStore.defaultDirectory()).snapshot()
            guard claim.accountID == account.accountID,
                  claim.petID == snapshot.identity?.petID else {
                throw CompanionCloudMemoryError.accountMismatch
            }
            let version = try store.nextConsentVersion(for: claim.petID)
            let access = try CompanionCloudAccess(
                baseURL: account.baseURL, bearerToken: account.bearerToken,
                syncConsentVersion: claim.syncConsentVersion,
                memoryConsentVersion: version)
            try await CompanionCloudClient().grantMemoryConsent(
                for: claim.petID, confirmedByUser: true, access: access)
            let grant = CompanionCloudMemoryStore.Grant(
                accountID: account.accountID, petID: claim.petID,
                consentVersion: version)
            try store.recordAcceptedGrant(grant)
            memoryGrant = grant
            message = "Cloud memory sharing enabled. Choose individual memories in the journal."
        } catch {
            message = "Could not enable cloud memories. No memory was uploaded."
        }
    }

    private func withdrawMemoryConsent() async {
        busy = true
        defer { busy = false }
        do {
            let store = CompanionCloudMemoryStore(
                directory: LocalPetStore.defaultDirectory())
            try store.withdrawConsent()
            memoryGrant = nil
            cloudMemoryPreview = nil
            memoryRevocationPending = try store.pendingRevoke() != nil
            message = "Cloud memory deletion is queued. Local memories remain."
            await performMemoryWithdrawal()
        } catch {
            message = "Could not queue cloud memory deletion. Local memories were kept."
        }
    }

    private func retryMemoryWithdrawal() async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        await performMemoryWithdrawal()
    }

    private func performMemoryWithdrawal() async {
        guard let account else { return }
        let store = CompanionCloudMemoryStore(
            directory: LocalPetStore.defaultDirectory())
        do {
            let client = CompanionCloudClient()
            _ = try await store.retryPendingRevoke(account: account, deleteActivity: {
                eventID, petID, access in
                try await client.deleteActivity(eventID, for: petID, access: access)
            }) { petID, access in
                try await client.revokeMemoryConsent(for: petID, access: access)
            }
            memoryRevocationPending = try store.pendingRevoke() != nil
            if !memoryRevocationPending {
                message = "Cloud memories and linked reports deleted. Local copies remain on this iPhone."
            }
        } catch CompanionCloudMemoryError.accountMismatch {
            message = "Sign in with the Apple account that shared these memories to delete them."
        } catch {
            message = "Cloud memory deletion is pending and will retry when online."
        }
    }
}
