# Turning Keys 1.6 proof and recovery results

**All 77 submitted queries passed. Whole-protocol verification remains open.** Each row describes a model and the boundary of its proof. Several models cover the same property.

## ProVerif 2.05 · 43 symbolic queries

[ProVerif](https://bblanche.gitlabpages.inria.fr/proverif/) checked secrecy and the events that must precede an acceptance. A unique match ties each acceptance to a distinct send. The network may intercept and reorder messages. Each session uses ideal cryptography and a bounded number of steps.

| Model | Count | What the proof establishes | Scope |
|---|---:|---|---|
| [Pair](formal/pair.pv) | 2 | An accepted offer has a matching signer. Connected endpoint labels differ. | Pinned cards, fresh labels and one epoch. |
| [Session](formal/session.pv) | 5 | The first payload stays secret. Opening, both confirmations and receipt each have a unique matching origin. | Private single-use invitation, pinned offer and ideal key operations. |
| [Mailbox](formal/mailbox.pv) | 3 | Login follows a challenge response. Durable receipt follows queueing. Deletion by receipt follows durable processing. | Honest relay, protected transport and one row. Durability is an event. |
| [Disposition](formal/disposition.pv) | 3 | Acknowledgement follows queueing. Receipt-based removal follows an acknowledgement after processing or discard. | One row, honest relay, protected channel. |
| [Renewal](formal/renewal.pv) | 4 | Text and media stay secret with the prior root exposed. Opens match sends. Acknowledgement follows commit. | Clean turn secret and protected header key. One ordered exchange. |
| [Handoff](formal/handoff.pv) | 3 | Applied transfers have authorization. Both steps of a completed chain have approval. Recorded departure follows a signed exit. | Trusted predecessor, two linked transfers and one departure. |
| [Conflict](formal/conflict.pv) | 3 | A freeze has two distinct issued grants and a retained first grant. A duplicate has an issued, retained grant. | One signer and predecessor, two records. No guarantee that every peer learns of a conflict. |
| [Recovery](formal/recovery.pv) | 4 | A commit follows request, approval and replay. Resumed delivery follows commit, matches a send and keeps the payload secret. | Surviving record, pinned successor and fresh authenticated channel. |
| [Composition](formal/composition.pv) | 5 | Session setup carries signed evidence into resumed delivery. Installation requires approval. Delivery requires the decision, dispatch and both confirmations. The payload stays secret. | One handoff. Trusted member binding, full ideal digest comparison and fresh session. |
| [Document](formal/document.pv) | 4 | Both parts stay secret. Checked pieces and the assembled document match their origins. | Two parts in reverse order, ideal digest and independent keys. |
| [Controls](formal/controls.pv) | 5 | Original and edit stay secret. Changes and retraction have matching requests. Disclosure requires both opt-ins. | One eligible revision and audience. Time and eligibility supplied. |
| [Contact](formal/contact.pv) | 2 | A local mark requires both a signed attestation and a local scan. | Trusted scan channel and one direction of comparison. |

All 12 models reached an intended event in 15 reachability checks, including separate discard, commit, conflict and duplicate paths. No progress guarantee follows.

## CryptoVerif 2.13 · 34 computational queries

[CryptoVerif](https://bblanche.gitlabpages.inria.fr/cryptoverif/) derived probability bounds under its default library assumptions. The logs give each bound and its dependence on the number of sessions, primitive usage and running time. No numerical security score follows from the query count.

| Model | Count | What the proof establishes | Scope |
|---|---:|---|---|
| [Relay](formal/relay.cv) | 1 | Each successful challenge has a distinct matching response. | Pinned mailbox and domain. Bound includes nonce collisions. |
| [Authority](formal/authority.cv) | 1 | An accepted signed body was issued. | One membership credential. Repeated delivery allowed. |
| [Membership](formal/membership.cv) | 3 | Pair offers, transfers and departures match issuance under one credential. | Distinct, typed inputs. Roster validation and revision ordering are separate. |
| [Contribution](formal/contribution.cv) | 1 | A fresh shared contribution stays secret with public key and capsule visible. | One honest encapsulation per key under IND-CPA security. No decapsulation service. |
| [Expansion](formal/expand.cv) | 2 | Root and chain outputs each remain secret when the next header key is public. | Uniform input key, three tagged blocks and a pseudorandom function. |
| [Chain](formal/chain.cv) | 1 | The preceding message key remains secret given the next chain value. | Uniform starting chain and distinct labels. |
| [Envelope](formal/envelope.cv) | 2 | Payload secrecy and a unique corresponding send for each store. | One fixed-size random payload and one opening attempt per key. |
| [Fan-out](formal/fanout.cv) | 2 | The same payload stays secret across pairwise sends. Each store has a unique matching send. | Independent recipient keys. All recipients remain honest. |
| [Two packets](formal/two-packets.cv) | 3 | Both payloads stay secret after disclosure of the following chain state. Stores match unique sends. | Two consecutive sends from a uniform starting chain. |
| [Turn](formal/turn.cv) | 4 | The new root and both payloads stay secret. Stores match unique sends. | Derivation starts after extraction. The subsequent chain state and next header key are public. |
| [Rekey](formal/rekey.cv) | 4 | The same three secrecy results and store correspondence follow from a fresh encapsulation with a public prior root. | One authenticated turn. Additional extraction assumption below. |
| [Resume](formal/resume.cv) | 5 | Signed authorization precedes resumed delivery, with the rekey secrecy and store results. | Pinned signer, two packets, correct peer selection. |
| [Relay E](formal/relay-ed.cv) | 1 | Alternate bound for authenticated login. | Deterministic signature bound. |
| [Authority E](formal/authority-ed.cv) | 1 | Alternate bound for signed decisions. | Same typed authority record. |
| [Membership E](formal/membership-ed.cv) | 3 | Alternate bounds for signed offers, transfers and departures. | Same typed membership inputs. |

**What recovery requires.** Both rekey and resume assume a pinned fresh recipient key and matching shared secrets. Extraction assumes HMAC with a hidden input acts as a pseudorandom function of the public salt. This assumption goes beyond ordinary HMAC security with a hidden key. Extraction and expansion are separated in the model.

Both signature checks run in the signature models. Changing the proof order gives separate bounds for login and governance using the deterministic or probabilistic signature assumption. The E rows repeat the same goals. Packet proofs assume fixed lengths and one opening attempt per position. Headers and outer sealing remain outside those proofs.

## Bounded checks of persistent state

Three finite reference models explored every reachable state and enabled transition in their respective bounds. Counts include transitions that leave the state unchanged. These checks are separate from the 77 prover queries. They assume atomic durable writes and authenticated inputs.

| Model | States | Transitions | Checked behavior and bounds |
|---|---:|---:|---|
| Delivery | 87 | 441 | One logical message under two queue numbers. Retries, write failures, expiry, lost acknowledgements and restarts preserve at most one effect. Receipt-based deletion requires prior commit. |
| Authority | 168 | 1,462 | Three linked transfers, one competing grant and a pending record. A conflict persists across restart, an offline owner gains no successor by timeout and a retired recipient receives no new send. |
| Session | 184 | 1,333 | Four positions, two retained keys and an abstract clock. Keys are consumed at most once. Expiry persists. A failed write leaves state intact. New data cannot postpone a pending reply. |

For two crossing starts, both peers selected the lower starter ID in all 10,080 distinct schedules of four confirmations, one duplicate and one restart per peer. This result assumes both starts ultimately confirm and that each selection is persisted atomically. Production queue sizes, clock durations and operating system behavior are outside these bounds.

## Recovery fixture

A temporary five-member group lost its first queued handoff after a simulated 30-day disconnection. A late message key expired. A surviving peer retained two signed decisions. A new pair carried a synchronization request and both replies. The returning device restored state before a write and again after committing a record but before acknowledging it. The queue ignored an acknowledgement from a different mailbox. The group accepted the two handoffs, processed the former owner's signed departure and a subsequent removal, and converged on three active members.

A fresh text and a 600,000-byte document crossed the same local Dart and SQLite test boundary. Each of the 19 pieces was sealed, queued, opened, persisted and acknowledged. The receiver checked the full document digest. The deadline survived serialization. The queue accepted 600 rows through one established door, equivalent to 30 maximum-size files including their descriptors when otherwise empty.

The test uses real copied Dart modules for the ratchet, account operations, signed record binding, group snapshot application and part codec. It uses the Node server's queue and SQLite adapter. Temporary, synthetic inputs never use the user's identity. The fixture supplies endpoint-to-membership bindings, local file checkpoints, dispatch and clock changes. It bypasses real networking, authentication to a running server, mobile UI, platform vault storage, and actual process or power loss. It demonstrates protocol component interoperability. It does not demonstrate automatic recovery of a compromised phone.

## Source and state proofs

**Z3 5.5.0 discharged 76 obligations.** A small translator reads selected conditions from a pinned copy of the Dart and JavaScript sources. It maps pure Boolean and arithmetic expressions to logic, treats library calls as typed inputs and checks selected statement order. Every premise was satisfiable. For each obligation Z3 then established that its conclusion follows from those premises.

| Scope | Checks | What follows under the listed assumptions |
|---|---:|---|
| Source expressions and local models | 52 | Selected guards on membership, invitations, signatures, protocol version, message sizes, typing, storage frames and queue rows. This count includes checks of constants and manually translated loops. |
| Concurrent state and history | 24 | Under atomic transitions, independent slots commute, duplicate confirmations preserve the selected starter, a committed packet reference keeps its body, and an accepted logical message has at most one effect while its marker persists. |

**Coverage of the app.** The guards on group snapshots require an authorized sender, increasing revision and consistent policy counters. Handoffs check the predecessor, successor, term and local inclusion. A direct invitation must preserve the profile choice and recheck the conversation after creating the link. The signature predicates require both verification results. These are necessary conditions on the successful paths examined.

**Coverage of the server.** Sign-in checks bind the claimed identity to the supplied card and both verifier results. The app and server use the same challenge prefix and field widths. Queue selection and deletion use the mailbox and sequence predicates. The argument assumes non-null, correctly typed SQL values, exact integer conversion and a correctly authenticated connection. It excludes driver and storage implementation details.

**Key derivation.** The check compares the one-, three- and five-block expansion loops with the HKDF recurrence under the same abstract MAC. It checks the packet classes and the three header widths. It supplies no hardness result for HMAC, X-Wing or either signature implementation. Concrete algorithms, native code, entropy and erasure remain trusted.

**Concurrency.** Induction applies to arbitrarily many steps of the stated abstract transitions. The history argument assumes one certified sequence of owners and agreement on its anchor. Equal prefix positions imply the same owner. Authenticated departures persist for that admission. The result does not guarantee that peers obtain the same evidence or that every asynchronous callback implements one such transition.

**Evidence boundary.** The source extraction, operator mapping and transition abstractions require review. The checker reads 17 source files and records the selected expressions. It does not interpret complete Dart or JavaScript programs. A source digest identifies exactly what was tested. It supplies no evidence for later edits.

## App and server execution

These local runs exercise the real app and server code using synthetic accounts and temporary storage. Results refer to the captured source files. Later edits need their own checks.

| Run | Result | Interpretation |
|---|---|---|
| Flutter | 670 passed, 2 failed | The full run includes one extra test for pending packets and restart state. Failures and reruns are recorded below. |
| Node relay | 35 passed, 2 skipped | The two Worker-specific cases ran in the local Worker simulator. |
| Worker simulator | 25 passed, 12 skipped | All 37 distinct server tests passed in at least one runtime. No production deployment was exercised. |
| SQLite restart | 4 of 4 | A child process was forcibly stopped after insertion, retry, acknowledgement and repeat acknowledgement. The real queue reopened after each stop. The other mailbox retained its row. |
| App restart | 5 of 5 | Restored before staging, after staging, after publication, after retirement and after cleanup. Checked ratchet state, exact pending bytes and part cursor with simulated preferences. |

**Confirmation display.** At 320 × 640 logical pixels with text scaled to 200%, the chat column overflowed by 68 pixels. The test found no remaining “Not confirmed yet” label where it expected one. This reproduced in isolation and in the later test snapshot. It concerns the visible sender warning. The result alone says nothing about cryptographic acceptance.

**Group alias.** A shared test helper expected a private profile name in a group using an alias. The corrected workspace assertion expected the selected alias. It passed against the original app snapshot, including the checks for six distinct endpoints and no shared delivery keys. Both cases were repeated on a later snapshot with the same outcomes. All 76 Z3 checks passed again on that snapshot.

**What a receipt means.** The app can acknowledge a processed packet, a duplicate or a packet it has decided to discard. For example, it disposes of a packet it cannot unseal and can retire an older item when a bounded waiting list fills. A relay acknowledgement allows a queue row to be removed. It cannot establish that a person read a message or that the app displayed or stored the content. Expiration and mailbox retirement are separate deletion paths.

**Storage limit.** The app writes an encrypted packet body before publishing the ratchet and packet reference. Cleanup follows retirement. The five restored snapshots represent these boundaries. Mobile filesystem ordering, failed writes across multiple stores, storage rollback and sudden device power loss still require separate guarantees.

The evidence package contains the model sources, terminal logs, test runners, checksums and a 211-file source manifest. The primary manifest begins with SHA-256 prefix 7ff08d44e63e75ff. The full digest is in the package checksums.

## Ownership schedules

All 873 orders for one through six handoffs completed using a harness buffer. The application can instead request missing predecessors again. The fixture rejected 150 wrong-field records and 30 replays. A 32-member snapshot with 80 departed entries fit the packet limit. A member missing 33 transfers could not advance with the last 32 alone. Restoring the earliest record from a surviving copy allowed the chain to complete across a restart.

## What remains open

| Area | Evidence still needed for a complete claim |
|---|---|
| Composition | One argument connecting invitation and identity authentication, simultaneous sessions, repeated direction changes, signed history, media and relay delivery under the same adversary. The integrated symbolic path covers one successful recovery. |
| Exact wire format | Show that concrete parsers, lengths, padding, byte order, signature inputs, counters, roster stamps, version rejection and error paths implement the typed models. |
| Key lifecycle | Specify exactly which secrets can be exposed at each stage. Prove recovery across repeated turns, skipped keys, credential replacement and rollback. Establish the assumptions for concrete hybrid key establishment, extraction and header protection. |
| Distributed state | Relate bounded histories to arbitrary interleavings of joins, departures, offline owners, multiple devices and conflicting evidence. Define progress conditions when evidence expires or peers remain partitioned. |
| Implementation and privacy | Connect model events to Dart and relay transactions. Establish end-to-end mobile crash durability, erasure, timeouts and background behavior. Specify observable traffic and prove any metadata privacy claim against that observation model. |

**Release assessment.** The models provide evidence for the listed properties under the stated assumptions. Whole-protocol security, implementation correctness and guaranteed recovery after loss of all trusted evidence remain unproved. Keep version 1.6 in review.

## Reproduction

From the unpacked directory, run the commands below with the indicated tools available. The native tests require the matching app source, its installed Dart dependencies and macOS native libraries. The JSON results include source hashes. The source checkout can be kept read-only. Set PROVERIF and CRYPTOVERIF to absolute paths when they are outside PATH.

```sh
python3 -B tests/prove.py
python3 -B tests/witness.py
python3 -B tests/state_space.py
python3 -B tests/session_states.py
python3 -B tests/run.py /path/to/nudge/app /path/to/dart-sdk
python3 -B tests/run.py /path/to/nudge/app /path/to/dart-sdk group
```

The witness script asks the prover to negate a successful terminal event. Refutation establishes an executable path in that symbolic process. The fifteen successful traces guard against claims that hold merely because the model cannot finish.


### Implementation checks

Use a dedicated copy of the source tree with the project dependencies installed. The manifest covers the client, relay, selected native source, tests and conformance files. Compare it with the output of the snapshot command before interpreting a rerun. The storage test is supplied here as an extra. The standalone tests use synthetic accounts.

Use Python 3 with z3-solver 5.5.0.0, Node 22.16.0, the checked-out Flutter SDK and local Wrangler 4.172.1. The solver script records a property after the premise is satisfiable and the premise together with the negated conclusion is unsatisfiable. Assertions must stay enabled. The companion files followup.json and followup-source.json identify a later source snapshot and its repeated solver checks. The Flutter logs replace the test folder prefix with a relative path.

```sh
python3 -B tests/snapshot.py /path/to/copy
python3 -B tests/prove_source.py /path/to/copy
node --disable-warning=ExperimentalWarning tests/crash.mjs /path/to/copy/server
python3 -B tests/local_worker.py /path/to/copy/server /path/to/copy/server/node_modules/.bin/wrangler
(cd /path/to/copy/server && node --disable-warning=ExperimentalWarning --test --test-reporter=tap test/*.test.js)
cp tests/storage_test.dart /path/to/copy/app/test/tk16_storage_test.dart
(cd /path/to/copy/app && flutter test --no-pub --concurrency=3 --reporter=expanded)
```

The files server.tap and worker.tap refer to the same server source. The complete Flutter run is app-final.log. Setup retries before the recorded run included an incomplete sticker fixture and a transient copy that lacked the in-progress profile widget. The recorded run used a fresh copy with both present. The single-case runs are ui-case.log and alias-case.log. The corrected group test file has its own hash in alias-retest.sha256. Repeat the two affected cases with the later source manifest using test/group_screens_test.dart and test/group_chat_test.dart. The project source and upstream binaries are kept separate from this evidence archive.
