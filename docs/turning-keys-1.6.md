# Turning Keys 1.6 in Nudge

**Application companion.** For the exact specification used in the paper, read the [archived 1.6 draft](../verification/turning-keys-1.6.md) and [verification results](../verification/RESULTS.md).

Turning Keys gives each relationship its own endpoints. A group has one membership history. Members exchange messages over separate pairwise sessions. A returning device can rebuild authority from retained signed records after the relay has discarded old mail.

This document revises the Turning Keys 1.5 profile for the clean-start implementation. **1.6 is the specification revision.** The tested source still uses wire value 15, storage generation 5 and the existing domain strings. Keep these literal bytes for the profile described here. This draft does not announce a deployed version 16 or authorize mixing incompatible builds. A distinct wire release requires coordinated client, relay, link, vector and domain updates.

**Implementation note.** [Nudge](https://github.com/vivekshivarajkumar/nudge) ships the 1.5 profile. See [implementation status](../STATUS.md) for the remaining recovery work. The text below includes current Nudge application details for invitation tickets, identity updates and restricted media. These clarifications postdate the paper and are outside its reported experiments.

## Reading guide

- [Recovery rules](#recovery-rules) define when a device may resume sending and when it must pause.
- [Relay state machine](#relay-state-machine) and [session state machine](#session-state-machine-and-packet-layout) cover delivery and renewal.
- [Application envelopes](#application-envelopes) cover chat, media, edits and optional disclosures.
- [Membership](#membership-state-machine) defines authority, signed transfers and departures.
- [Evidence and limits](#evidence-and-limits) separates proved properties, executable results and remaining work.

MUST denotes a required rule for this draft. SHOULD denotes a recommended rule with exceptions that must be justified. MAY denotes an optional operation. Recovery requirements in this draft include acceptance criteria still to be exercised on mobile devices. The [test report](../Turning-Keys-1.6.pdf) states exactly what ran.

## Recovery rules

### What survives an outage

The receiving device retains its own identity credentials, local group record, current trusted owner card, ownership term, revision, active membership, recorded departures and durable delivery state. A live member may retain original signed handoffs. Ordinary message keys have their own retirement policy. A relay queue is temporary delivery storage.

Keep three questions separate.

| Question | Evidence required | Action if evidence is missing |
|---|---|---|
| Was this delivery already processed? | Durable mailbox and delivery record, plus application deduplication state | Retry from the last committed state. Never acknowledge a transient write failure |
| Who can administer the group? | The last locally trusted owner and an unbroken sequence of authorized changes since that term | Request missing records. Hold affected traffic on an authenticated gap. Never infer authority from elapsed time |
| Is this relationship usable again? | An authenticated current endpoint binding and an established pairwise session | Reconnect or re-establish the pair. A lost membership identity requires a new authorized admission |

A device that loses all local credentials cannot recover prior authority from a display name, a mailbox address or a copied roster alone. A new admission uses fresh credentials and begins with the approved current view. It receives no automatic grant to old messages.

### Delivery and restart

1. **Before posting**, stage the sealed bytes, advance the session and durably commit the reference, destination, retry label and application cursor. A failure before commit leaves no released packet. On restart, retransmit the committed packet when still eligible.
2. **Before accepting**, check authenticated sender, local eligibility, payload class, size and revision. Commit authenticated receive state, the application effect or bounded pending record, and duplicate information together. A speculative decryption must not advance durable state.
3. **After commit**, acknowledge the exact sequence in the correct mailbox. If the acknowledgement was lost, repeat the acknowledgement without applying the action again. A retry can reappear under a different relay sequence. Check application identity as well.
4. **On reconnect**, restore the saved renewal deadline. Recheck sender and audience membership, expiry and local holds before resuming a queued action. Never redirect an old packet to a replacement endpoint. Abandon obsolete attempts without rolling back the session.
5. **For media**, keep a separate cursor for each recipient. An unavailable recipient cannot prevent other recipients from progressing. Recover each immutable pending part before advancing to the next. Check the descriptor and whole-file digest before exposing a document.

This ordering assumes durable, rollback-resistant local state. The reference fixture simulates two restart positions by reloading serialized records. It does not demonstrate a mobile operating system's persistence guarantees.

### Restoring authority after disconnection

A membership credential identifies a particular admission to a group. It authenticates the member's offers and governance records. Each pair has separately generated endpoint identities on both sides. A peer forwarding a signed record supplies delivery only. The returning member still uses its own trusted predecessor to decide whether to accept it.

| Observation | Required transition |
|---|---|
| A different stamp or an untrusted claim of a new owner | Request synchronization over a current authenticated pair. The observation alone cannot change authority or establish a conflict |
| A valid newer roster within the trusted ownership term | Validate the entire snapshot before replacement. Preserve locally established departures |
| A retained transfer for the current predecessor | Check the predecessor card, signatures, term, increasing revision, designated successor, roster and recipient inclusion. Persist the decision and new state before acknowledging |
| A verifiable future predecessor from the currently trusted authority | Hold ordinary group activity, retain one pending record and request the missing chain. Permit the control messages required for repair |
| An out-of-order record without a trusted predecessor | Do not apply it. Retry from the last trusted term. Test harnesses may reorder available records locally, while a deployed peer can request them again |
| A duplicate or older decision | Apply no second effect. Check contradictory evidence against retained records before discarding it as stale |
| Two authenticated, incompatible transfers from the same predecessor and signer | Keep the group paused. Preserve the evidence and prevent automatic selection of either successor |
| Owner unreachable with no evidence of a change | Keep administration unavailable. Existing, undisputed peers can chat and leave |
| Confirmed owner exit without a valid handoff | Freeze administration. Never promote a member by timeout |
| Known removal or voluntary departure | Retire the old membership locally and cancel unsent content for that identity. Only fresh admission can restore participation |

After each successful handoff, reevaluate any pending record. Request an up-to-date snapshot from the resulting owner, reconcile exits, restore eligible pair connections, and resume ordinary sending only when the device is included, the pair is confirmed and no authenticated hold remains. A member who learns of a removal late can have sent prior traffic to the former member. No delivery rule can recall those copies.

**Retention boundary.** Keep up to 32 recent transfers separately from chat keys. If the first of 33 missed transfers has disappeared from one peer, ask another eligible peer for the missing earlier decision. A later valid signature cannot fill an unknown predecessor. If every usable copy has disappeared, explain that administration cannot be restored and allow explicit creation of a separate group. Never extend chat-key retention to bridge that gap.

### Session recovery and its limits

Restore a healthy session from its last durable state. If that state is unavailable, establish a fresh authenticated session using the existing trusted relationship and current offer. New mail may resume when the normal confirmation rules are satisfied. A new session does not make an expired skipped message key available again.

Temporary exposure of a past chain and ongoing control of a device have different outcomes. Recovery of confidentiality requires clean endpoints, trustworthy identity bindings, fresh secret contributions and authenticated processing by the relevant peer. No fixed elapsed time, number of messages, quiet answer or delivery acknowledgement establishes that a device is clean. A compromised identity requires credential replacement and a freshly authorized binding. A device must never claim security recovery solely because its queue is empty.

### Worked recovery

Vivek transfers ownership to Alice. Alice later transfers it to Dana. Charlie has been offline for 30 days. A remaining member has retained both signed decisions. Charlie requests the records over a confirmed pair, applies Vivek's decision first and Alice's second, and checks Dana's current roster. Charlie then applies a signed exit and a removal. A new message and file can arrive over the restored relationship. Expired chat packets stay expired.

The executable example uses temporary identities and actual encrypted envelopes. It assumes the harness has established the correct binding between a membership and a fresh pair. See [the exact fixture boundaries](../Turning-Keys-1.6.pdf).

## Cutover

Use new relay storage, a matching app and fresh invitations. No version negotiation, import, multi-admin transition or fallback is defined. A mismatch MUST fail closed. The app uses local storage generation 5. On a populated older installation it blocks messaging until the user confirms deletion. This drops relationships, chats including hidden ones, membership, ratchets and verification state. The local profile, appearance and sticker packs can stay. Fresh privacy defaults apply. A failed reset can be retried. No remote deletion of copies on other devices is implied.

## Scope and boundaries

A conversation has a local identifier, a relationship identity and mailbox, shared lifetime policy, and private disclosure preferences. A participant uses fresh keys for each new relationship. A group consists of one membership record and independent pairwise sessions with distinct endpoint identities at both ends of every pair. An invitation bootstraps a conversation. An envelope carries one encrypted communication. A mailbox holds sealed envelopes temporarily.

| Reference module | Interface and state under app/lib |
| --- | --- |
| Identity | `core/crypto.dart`, `identity.dart` provide Account, IdCard, Invite and verification |
| Session | `core/ratchet.dart`, `ratchets.dart` manage the pairwise turns and persisted Talk records |
| Conversation | `core/models.dart`, `groups.dart`, Store and its group and activity extensions manage policy, membership and outboxes |
| Transport | ChatTransport, `xmpp.dart`, `line.dart`, `letterbox.dart`, `mailbox.dart`, Road and Tor carry traffic |
| Storage | `core/vault.dart`, `chat_log.dart`, `ageing.dart` maintain encrypted storage, recovery and expiry |
| Media | `core/files.dart`, voice, sticker and Android document adapters handle bounded file streams |

These are responsibility boundaries in one app. Store coordinates the modules. No global directory, public groups, backup recovery, linked devices or successor election is defined.

## Encoding

Bytes concatenate left to right. Quoted protocol labels use UTF-8 with `\n` denoting one LF. H is SHA-256, MAC is HMAC-SHA-256. Hex is lowercase. B64 is standard padded base64, U64 is URL-safe base64 without padding unless specified. JSON is compact UTF-8 with string keys. Hash inputs use the indicated array order, no spaces, unescaped non-ASCII, JSON escaping for quotes, backslashes and controls, and decimal integers. Times are Unix milliseconds unless specified. Reject a wrong version, malformed length, invalid authentication or unknown kind. Optional fields may be omitted. Ignore unknown extension fields. Never treat invalid input as authority for a change.

A card is Ed25519 public key (32), H(ML-DSA-65 public key) (32), H(identity X-Wing public key) (32). ID is hex(H(card) || H(H(card))[0:4]), 72 characters. Validate the checksum and match each received card to its expected ID. Reject self, invalid and weak keys. Use independent secure randomness for new keys, secrets and message IDs.

### Invitations and offers

- `nudge://add/15.CODE` or `https://host/add#15.CODE`. CODE is U64 of the 32-byte ID hash, 16-byte initial door key, H(offer public key) and 16-byte invitation secret S, in that order. Exactly 128 characters follow `15.`. Manually copied group links append `?g=2`. Direct group cards append `?g=3.TICKET` as specified below. A custom relay may append `?s=host` or `&s=host` on the app link. Use the HTTPS host when present. Keep the fragment private.
- A normal direct invite is single-use. Unused direct links expire locally after 24 hours, with a displayed QR held while shown. Each joining device creates a fresh identity. An accepted invitation is replaced by peer-specific doors. A reusable group link has its own mailbox. The owner must approve shared-link requests in the app. Copying or sending the reusable link does not add anyone. The separate one-use link preauthorizes its first valid use.
- Offer bytes are a fresh 1216-byte X-Wing public key P followed by the 96-byte card encrypted with a 16-byte tag. Use AEAD below, key K(L,S,`card\n` || ID,1), associated data ID. Check the offer fingerprint before starting. Each group endpoint supplies its own secret and fingerprint through a signed private introduction. Rotate pair offers every seven days, retaining prior private keys for four days for delayed packets.
- A group pair opening door is U64(MAC(endpoint secret, `nudge-group-door-v2:` || recipient ID)[0:16]). Other doors are private 16-byte capabilities. A peer learns its return door inside each packet. Relay door hashes are hex(H(raw door)). Do not log doors or invitations.

## Relay state machine

One connection per mailbox. Use TLS in production. WebSocket `/ws`, subprotocol `xmpp`, header `x-nudge-id` equal to the mailbox ID. Use one XML element per text frame up to 65,536 bytes with no DTD, comment or processing instruction. Namespaces are framing `urn:ietf:params:xml:ns:xmpp-framing`, SASL `urn:ietf:params:xml:ns:xmpp-sasl`, bind `urn:ietf:params:xml:ns:xmpp-bind`, streams `http://etherx.jabber.org/streams`, client `jabber:client` and TK `urn:nudge:e2e:15`.

| State | Required exchange | Next |
| --- | --- | --- |
| Open | Send framing `open` with to=domain and version=1.0. Receive framing open and stream features offering the required mechanism | Authenticate |
| Authenticate | SASL `auth` mechanism `X-ED25519-MLDSA65-TK15`, text B64(ASCII ID). Receive SASL challenge containing B64(32 random bytes) | Respond |
| Respond | SASL `response` with B64 of the proof below. Require SASL success | Reopen |
| Reopen | Repeat open and require bind and TK mailbox features | Bind |
| Bind | Client `iq` type=set, id=bind, empty bind child in bind namespace. Require result with bind/jid `ID@domain/phone` | Ready |
| Ready | Register doors, collect and acknowledge envelopes, refresh doors or retire the mailbox | Ready or closed |

Sign `nudge-auth-v15\n` || domain || LF || ID || LF || nonce. The proof contains Ed public key (32), ML public key (1952), X-Wing identity public key hash (32), Ed signature (64), ML signature (3309). Recompute the ID and require both detached signatures. Consume the challenge once. A failed authentication emits SASL failure and closes. Reject suspended sessions from other versions.

Send TK `doors` with optional `open` hash attribute, `keys` child with zero to 32 space-separated door hashes, optional `offer` child with B64(1328 bytes). Replace the full set atomically. Sort the keys. Each established group mailbox serves one peer. The local membership credential never registers a mailbox. Wait for empty TK doors before relying on it. TK `gone` deletes a mailbox and receives gone then close.

A client-namespace `message` with type=chat and to=`ID@domain` carries a TK `payload` with B64(sealed bytes). Stored messages include decimal `seq` and `hour` (floor of receipt time in Unix hours). Live messages omit both. Allow 100 outstanding stored messages. After durable processing, send TK `received` with the same seq. This removes the queued copy. A duplicate already processed is acknowledged again. Drop irrecoverably malformed payloads, never acknowledge transient local storage failure as success. Reconnect for unconfirmed deliveries. Stream errors close the connection. Conditions include not-authorized, host-unknown, invalid-namespace, bad-format, unsupported-encoding, restricted-xml, not-well-formed, policy-violation, connection-timeout, internal-server-error and undefined-condition.

Use separate unsigned HTTPS connections per recipient, with no cookies or sender ID. Both endpoints require `x-nudge-version: 15`, `x-nudge-to` (ID) and `x-nudge-door` (U64 door, 22 characters).

| Request | Additional fields | Success |
| --- | --- | --- |
| GET /offer | No body | 200 with raw offer |
| POST /send | Binary sealed packet, `x-nudge-mid` of 8–64 URL-safe alphanumeric, minus or underscore characters, optional `x-nudge-live: 1` | 204 for accepted, duplicate or best-effort live dispatch |

Use an opaque stable mid per recipient, session start and logical delivery for retries. Never reuse across recipients. The default relay accepts at most 48,128 bytes, with a 1,000-message queue and three-day retention. The reference SQLite queue limits a single established door to 600 queued rows and all established doors in a mailbox together to 800. The open door retains up to 200 rows. At 20 packets per maximum-size document, a single established door can therefore hold at most 30 such complete deliveries when empty and used only for those deliveries. Rows use an hour bucket. Expiration is evaluated on a sweep. Limits and sweep times can vary. Live delivery is never queued. 400 means malformed, 403 denied or stale door, 404 unknown route, 408 timeout, 413 oversized, 429 rate limited, 500 internal failure and 507 full. Do not follow redirects. Recover stale doors through current session or owner state. Back off and retry transient failures, preserving order. HTTP success means relay acceptance only.

Stage the sealed body under a local encrypted record. Commit its reference, the delivery label and the advanced session together before posting. Reuse the saved bytes and label on a retry of that packet. Apply a matching relay acceptance to the outstanding entry and media cursor together. Only retry application data while the conversation still permits it. The local packet window is three days. A relay retry after acknowledgement or expiry can create another queue entry, so recipients must still deduplicate. This persistence ordering assumes functioning local storage. It does not prevent restoration of an old device image.

## Session state machine and packet layout

Use the libsodium X-Wing KEM (ML-KEM-768 plus X25519), 1216-byte public keys, 1120-byte ciphertexts and 32-byte secrets. Both signature algorithms and hybrid key establishment are mandatory. Chat content is unsigned. There is no cipher selection.

- L is the UTF-8 string `nudge-ratchet-v15`. K(salt,secret,info,n) is HKDF-SHA-256 output split into n successive 32-byte keys. Extract with MAC(salt,secret). Block i is MAC(extract, previous block || info || byte(i)), beginning at 1 with an empty previous block.
- AEAD uses XChaCha20-Poly1305-IETF, 24 zero nonce bytes and a single-use key, with the 16-byte tag appended. A repeated offer or encrypted card under the same key MUST have identical input. Header encryption uses XSalsa20-Poly1305 secretbox, fresh random 24-byte nonce followed by 16-byte MAC and ciphertext.
- Outer sealing uses libsodium crypto_box_seal to the recipient's Ed25519 public key converted to Curve25519, adding 48 bytes. Choose the smallest sealed size in 4096, 8192, 16384, 45056 that fits. A receiver checks lengths before parsing.
- Inside the seal, front = byte(15) || byte(mode) || mode-specific prefix || encrypted header. The remainder is AEAD of return door (16) || payload || byte(128) || zero padding to the chosen size. Associated data = sender ID || LF || recipient ID || LF || front. An empty payload is mandatory session traffic when a reply is due. Strip trailing zeros and require the delimiter.
- Every decrypted header starts with two unsigned 32-bit big-endian counts (length of previous sending chain, zero-based index in this chain), then the sender's fresh turn public key. The rest depends on mode. Use the same prefix, key pair and KEM answers throughout a sending chain.

| Mode | Prefix | After counts and public key | Plain header bytes |
| --- | --- | --- | --- |
| 1 opening | initial ciphertext C, encrypted starter card (112) | starter identity X-Wing public key | 2440 |
| 2 check | empty | turn ciphertext and identity check ciphertext | 3464 |
| 0 turn | empty | turn ciphertext | 2344 |

1. **Invited → opening.** Starter A encapsulates to B's validated offer P, producing C and Z. Encrypt A's card with AEAD, key K(L,Z || S,`name\n` || H(C),1), associated data B's ID. Compute D = H(`nudge-between-v2` || X25519(static A,static B)) using converted Ed25519 keys. Initial keys = K(L,Z || D || S,`start\n` || A || LF || B || LF || H(P) || H(C),5). In order these are root, A sending chain, A header, A next sending header, B first sending header. Use H(C) as the start identifier.
2. **Opening → awaiting proof.** B decapsulates, decrypts the card, verifies the identity key fingerprint in the opening header, and derives reciprocal keys. For its first reply B encapsulates independently to A's turn public key and A's identity X-Wing key. Use mode 2 and an empty application payload while uncertain. Keep unconfirmed starts separate. Defer group controls and membership decisions until authentication completes.
3. **Reply → established.** For a turn with peer public key U, ciphertext V and shared secret W, derive K(root,W,`turn\n` || H(U) || H(V),3). For the check replace the label by `check\n`, append the second secret to W and append H(identity public key) || H(check ciphertext) to info. Outputs are new root, new directional chain, next header key for this direction. Use the previously reserved header key for this turn. Require the check on the first answering turn. A decapsulates both and replies under a fresh mode 0 turn, even if empty. B's successful receipt confirms A. When simultaneous starts both become certain choose the lower starter ID. Keep up to four uncertain inbound starts, retaining superseded sessions for up to four days after settlement.
4. **Established → established.** For each direction change, encapsulate to the latest peer turn public key, generate a fresh local KEM pair and advance as above. Within a chain, message key = MAC(chain, byte(1)), next chain = MAC(chain, byte(2)). Save advanced state before transmission. On receipt try skipped keys, current header and next header. For a new turn finish skipping through the previous chain length, reset the receive index to zero and invalidate the old sending chain. Limit forward skips to 100,000 and retained skipped keys to 200 for four days. Consume each key once. Commit speculative state only after authentication succeeds. Erase retired secrets. Never advance on an invalid tag.
5. **Idle → quiet answer.** Receiving application traffic without a reply schedules an encrypted empty answer for renewal. The reference delay is randomized over 30–120 minutes. Persist one deadline per pair with the received state. Further messages cannot postpone it. Sending a real reply clears it. Resume overdue work on reconnect or restart. Empty answers do not trigger endless answers. Setup challenges, quiet answers and relay acknowledgements operate independently of every disclosure setting.

## Application envelopes

Use `v` = integer 15. Ordinary payloads are JSON objects. Generate a random 16-byte ID as 32 hex digits. For a group message use 16 random hex digits R followed by the first 16 hex digits of H(`nudge-group-v1\n` || sender membership ID || LF || R). Check authorship before accepting group messages and deletions. Application IDs are distinct from mailbox sequence numbers and HTTP mids.

| Message field | Value |
| --- | --- |
| v, id, k, b | Version, message ID, kind string and body string. IDs and reply IDs are bounded at 64 characters. Text is bounded at 16,000 UTF-16 units and 36,000 UTF-8 bytes, subject to packet fit |
| t, n, p | Write time, display name (24 Unicode scalars after cleanup), avatar string or empty. Group avatars use drawn faces only |
| o, q | Optional placement time and reply message ID |
| x | Optional lifetime in hours, 24 or 168. Omit for persistent messages |
| h, l | Optional group stamp and previous message ID for this recipient |
| w | Optional object of up to six group message IDs to U64(first 20 bytes of H(`nudge-said-v1\n` || JSON([id,k,b,q,x,t]))). Use null for absent entries in the digest array |

Senders MUST fit the final encoding including JSON escaping. Treat placement older than four days or more than ten minutes ahead as absent. Clamp future display times to receipt time. Check display time against the relay hour with ten minutes slack, falling back to receipt on disagreement. Order by placement and ID where possible, tracking late, duplicate and missing messages.

| k | Body |
| --- | --- |
| hello | Decimal initial lifetime 0, 24 or 168 for a new direct relationship. Zero means never. Subsequent greetings cannot reset policy |
| text, nudge | Text, or empty for a nudge |
| words | Style, vertical bar, 1–24 grapheme clusters. Styles are love, party, night, laugh, angry, sorry, hello, wow, chill, neon |
| sticker, named | Built-in sticker catalogue ID, or a name-enabled ID then vertical bar and a single-line name of 1–40 graphemes |
| invited | Direct group invitation or legacy shared link, then vertical bar and group name |
| added | 32-hex file ID then vertical bar and decimal part count |
| voice | Decimal milliseconds (1–6 digits), vertical bar, 1–48 lowercase hex amplitude digits, vertical bar and decimal part count. Reference recorder limits recordings to two minutes |
| document | Compact JSON string encoding [filename, byte count, lowercase hex SHA-256 of the file] with optional integer fields for openings and duration as defined below |

Use the [presentation catalogue](../conformance/catalogue.json) for sendable sticker IDs, name-enabled stickers, avatar IDs, background colors and the zero-based chat theme index. A drawn avatar is an avatar ID, sticker ID or `mix-ABCDE` (five digits with inclusive maxima 9,5,7,6,9 respectively), optionally followed by `~` and a zero-based decimal background index. A private profile photo uses `photo|fileID|parts`, with a 32-hex file ID and 1–5 parts. Do not forward a photo descriptor to a group. Missing art may use a local placeholder. Theme revisions range from 1 through 2^53−1 and direct lifetime revisions from 1 through 2^40.

Local nick, event and theme rows never travel as message kinds. Treat unknown presentation catalogue items as unsupported. A document must have 1–600,000 bytes and a clean, trimmed name of 1–100 Unicode scalars without leading dot, slashes, control or directional override characters. Never interpret this as a path. For ordinary files use the system save picker. A user-exported copy is outside the disappearance policy.

A fourth field restricts an image or video to 1, 2 or 3 openings per receiving client. A fifth field is allowed only with one opening and sets a duration of 5, 10 or 30 seconds. For example, append `,1,10` before the closing bracket for a single ten-second view. Start the timer when the image appears or playback is ready. Close at expiry. Closing early or leaving the app ends a view. Omit both fields for an ordinary file. Reject any other values, types or extra fields. Clients that do not understand this form must reject the descriptor. Do not fall back to an ordinary attachment. Verify the bytes, inspect the media and enable screen protection before reserving an opening. Save the count locally before displaying the content. Do not send the count, show chat thumbnails, export or forward restricted media. Discard the receiver’s media after the last opening. The sender retains a copy for delivery under the normal expiry policy. The restriction depends on the receiving client and cannot prevent external recording.

Media uses separate encrypted JSON objects with v, k=`part`, id=`messageID-index`, f=file ID, i=zero-based integer index, b=B64(raw bytes). Pad JSON on the right with spaces to at least 31,600 bytes. Use established sessions and 1–19 chunks of 31,600 bytes except the final 1–31,600 bytes. Enforce 600,000 bytes overall, so index 18 carries at most 31,200 bytes. Private profile photos are limited to 150,000 bytes. Keep one part outstanding per recipient per transfer and progress independently. Send the descriptor to each recipient only after the relay accepts their final part. Pause on an authenticated gap or conflict and cancel on removal. Voice and document file IDs equal the message ID. Added stickers may reuse a separate file ID. Deduplicate by file and index. Require the declared parts before exposing a document and verify total length and digest. Purge unreferenced files on expiration or deletion.

### Notes, receipts and consent

Notes contain v, id, k and b (string up to 64 UTF-16 units, or 16,128 for edit). Use a new ID per operation, retained on retransmission. Only typing, here and gone use the live transport flag. Drop mismatched live/stored notes.

| k | b and handling |
| --- | --- |
| typing | Empty. Throttle to once per four seconds and clear after six seconds |
| here | `ask` requests presence, empty answers online |
| gone | Nonnegative decimal seconds since leaving (empty means zero), or `hide` to clear disclosure |
| delivered, seen | Newest received or read message ID. A read implies receipt. Group controls target only the author |
| name, nick, face | Initial display name, nickname (empty clears) or avatar descriptor |
| rename, nameApplied | Decimal revision, vertical bar, display name. Acknowledge the revision alone. |
| theme, life | Decimal revision, vertical bar, theme index or lifetime in hours. Higher revision wins, then lexicographically greater change ID |
| themeApplied, lifeApplied | Accepted change ID. Retry outstanding changes until confirmed or superseded |
| edit | Original ID, version 1–10, elapsed milliseconds and replacement text separated by the first three vertical bars |
| edited | Original ID and version separated by a vertical bar, acknowledging that revision |
| retract, retracted | Original message ID for deletion request and acknowledgement |
| react | Message ID, vertical bar, one emoji grapheme or empty to remove |
| verified | Empty. Peer reports its scan. Does not verify it locally |

**Direct group invitations.** New direct cards carry `?g=3.TICKET`, where TICKET is 16 random bytes encoded in lowercase hexadecimal. The owner uses a separate invitation mailbox for direct cards and stores each ticket with the intended direct peer locally. Manual links continue to use `?g=2`. The receiving mailbox determines the admission rule. Removing the suffix cannot convert a direct ticket into a reusable or preapproved link.

The applicant includes `ticket` and `directProof` alongside the ordinary signed pair offer. The direct chat account signs a revision-zero group decision over the compact JSON array `["direct-group-entry-v1", ownerDirectId, linkId, ticket, requesterId, memberId, name, drawnFaceOrNull, pair.code, pair.epoch]`. The owner verifies both proofs, checks the name against the contact, uses the contact’s group-safe avatar, and requires approval. The direct proof, peer IDs and ticket stay out of the membership list. The group membership key remains separate. This verifies control of the invited chat at admission. Saved identity labels are local, and later authenticated renames still work.

[Saved identities](https://github.com/vivekshivarajkumar/nudge/blob/main/docs/group-identities.md) have local references. Never transmit a reference in invites, group records or name updates. A rename has a fresh operation ID and independent increasing revision per conversation. Split a direct rename at the first vertical bar. Group controls use `o=name` with `version`, `name` and optional `face`, or `o=nameApplied` with `version`. An absent `face` preserves the previous drawing. An empty string clears it. Otherwise require a valid drawn avatar and reject photo descriptors. A direct chat receives picture changes separately via `face`. Accept updates only for the authenticated sender, only from active members in active groups, and only with a higher revision. Persist before acknowledging. Retry pending recipients after reconnect and ignore obsolete acknowledgements. Initial name announcements do not override renames. Nicknames, membership, mailbox routing and verification are independent.

Only the original author may edit sent text before 86,400,000 ms have elapsed. Check the authenticated sender and, for groups, the original author's membership ID. Send only to remaining members of the original audience. Groups use the same bodies inside pair controls. For delayed delivery the recipient checks the sender's stated elapsed time, which cannot establish a trusted creation time. Reject negative values, blank text, conflicting versions and missing or expired originals. Store versions in numeric order, display the highest version and retain the original and history only for the lifetime of the message. A forward is a fresh message to one destination with the current content and no original sender, reply context or revision history.

A direct identity proof instead uses raw `proof15\n` followed by the 1952-byte ML public key and 3309-byte signature over `nudge-contact-v2\n` || sender ID || LF || recipient ID. The QR string is `nudge-verify-v2:` followed by U64(Ed signature on the same bytes || H(ML signature)). Check the card binding, both signatures, direction and hash. Only local comparison marks this exact identity verified. A different identity requires fresh verification.

Device defaults for online, last seen, typing, read and delivery are all off. Each local conversation stores independent inherit, enabled or disabled choices. Inherit reads the current device default. No choices appear in relay state or a membership snapshot. Live presence and typing display require both peers to opt in. Disabling sharing cancels pending optional disclosures where still locally queued. It cannot recall a packet already sent. The default lifetime of 24 hours seeds new relationships. Direct participants share changes. A group owner sets group lifetime. Changes affect future messages. Local countdown starts at send completion or receipt.

## Membership state machine

Group controls are JSON with v=15, k=`pairs`, o=operation and id=32 hex digits (omitted on setup replies). A group starts at revision 1 with one owner and has at most 32 active members. Every admission creates a fresh membership credential used to authenticate decisions and introductions. It is distinct from every pair endpoint, the invitation mailbox, temporary applicant and direct chats. There is no group content key. The authenticated endpoint maps to a pinned membership ID. A JSON sender field alone never grants authority. Ordinary messages remain unsigned.

| State or operation | Preconditions and transition |
| --- | --- |
| Joining | Send `knock` over a temporary link session with c=B64(membership card), n=name, optional f=drawn face and pair=offer. A reusable link needs approval. A direct card also requires `ticket`, `directProof` and approval. A manually copied one-use link preauthorizes the first valid admission. Retry on reconnect. `wait` leaves the applicant pending, `no` or `full` ends the attempt. The accepted list includes the applicant, a distinct owner and the owner's signed pair offer |
| Introduction | Send `intro` with by, to, sealed and optional reply. An established member can forward the sealed endpoint offer. Verify the target, active membership, signature, card binding and pinned endpoint before attaching. Hold sends until the pair exists. Use independent keys, doors, session state and verification for every pair |
| Member | Exchange messages directly with current members. A member cannot publish a roster. `key` carries a signed pair offer with a newer epoch for the same endpoint. `proof` carries b=B64(contact proof), `verified` reports a comparison. `react` carries i=message ID and e=emoji or empty. `drop` carries i=sender's own message ID. `seen` and `delivered` carry i=target message ID |
| Owner | Admit, remove, rename, set lifetime or transfer. Publish a higher revision for each decision. On removal send `out`, retire the endpoint connections to the former member and discard ordinary pending sends. Revoke outstanding links on departure or transfer |
| Transfer | The owner chooses one current member without a separate acceptance step. Persist the decision and outbound copies. The old owner loses administrative rights. Receivers verify the signed state before changing authority |
| Departure | `bye` requires the leaving member's proof. A forwarding peer includes who=leaver ID. Process any attached handoff before departure. Record a tombstone, discard queued ordinary sends to the leaver and exclude their traffic. A remaining owner advances the removal counter and publishes a new snapshot |
| Frozen | Owner leaves without a transfer. Continue among remaining peers, allow voluntary departures, deny administration. An unreachable owner similarly stalls administration. Form a fresh group for recovery |
| Left | No messages or administration. Rejoining uses a new invitation and identity |
| Repair | A different stamp prompts `lost` with h=local stamp and rev=local revision. Empty h requests refreshed key information. Return missing signed `transfer` records, then request a current snapshot from the resulting owner. A known signed departure can be forwarded on disagreement |

### Snapshot and evidence

A pair offer contains code, card, epoch and proof. The code contains the endpoint ID hash, door, offer fingerprint and endpoint secret. Verify the endpoint card against that ID. The membership holder signs revision 0 with JSON([`pair`,target,requester,code,epoch]). For a knock, target is the invitation ID and requester the temporary applicant ID. Otherwise target is the receiving membership ID and requester the empty string.

The snapshot fields in encoding order are rev, o=`list`, n=group name (1–40 Unicode scalars), nr=name revision, pairs=1, term=last handoff revision (initially 0), sr=removal counter (initially 1), lh=lifetime hours (0,24,168), lv=lifetime revision and m=array of unique member records. Revisions are integers from 1 through 2^40. Active records carry c=B64(membership card), n=name, r=1 member or 2 owner, v=role revision, at=nonnegative join time and optional f=drawn face. A tombstone carries id, r=0, v and at. Send up to 80 recent tombstones. Retain departed IDs locally. Omission from the active list removes a prior member. Join time confers no authority.

Only an expected link may bootstrap the first snapshot. Subsequently require the authenticated current owner, strictly increasing revision, exactly one matching owner, own inclusion, unique IDs and no rollback of policy revisions. Reject a changed property at an unchanged property revision. Validate a complete snapshot before applying it. Ignore stale snapshots and duplicate decisions. Locally known departures dominate late lists.

A `transfer` record contains from, next, rev, prev, state and proof. Require the old owner, a distinct successor, the preceding term prev and a full resulting snapshot with rev=term equal to the decision revision. Sign JSON([`handoff`,prev,next,hex(H(JSON(state)))]) using the exact snapshot field order. One signature binds the full audience through its fresh membership cards. Check local inclusion. A peer can relay the original owner's evidence without gaining authority. A voluntary exit signs revision 0 with an empty payload.

Proof = B64(Ed signature || ML public key || ML signature) over `turning-keys-1.5/pair-group\n` || signing membership ID || LF || decimal revision || LF || payload. Verify the card binding and both signatures. Keep the last 32 handoffs independently of skipped chat keys. Request missing evidence before trusting a new owner. A future predecessor signed by the currently trusted owner pauses the group pending repair. Persist one such pending record. Conflicting verified handoffs from the same signer and predecessor within the retained history freeze the group. A bare claim by another member cannot freeze it. No timeout grants authority.

The stamp is the first 16 hex digits of H(JSON([rev,n,nr,sr,lh,lv,...rows])) with each row [ID,r,v] for active members sorted by ID. For in-person group comparison compute D for each active member in this order as H(ID || LF || decimal at || LF || decimal r || LF). Compute P = H(`nudge-group-code-v15\n` || concatenated D values). QR is `nudge-group-v15:` plus padded URL-safe base64 of P followed by the first four bytes of each D. Compare full P. Short prefixes only help locate differences. The spoken code uses the first 48 bytes of SHA-512(P) as twelve big-endian uint32 values modulo 100000, zero-padded to five digits.

### Consistency and limits

Assume one honest non-equivocating owner at a time, fresh identities, durable local state, authenticated sessions, and eventual delivery or repair of missing authority transitions, final snapshot and departures. Within an ownership term a newer full revision supersedes earlier revisions. Under these assumptions a valid handoff fixes the authority for the next term and tombstones only grow. Taking the latest authorized active set minus final departures therefore gives the same surviving participants. This is a design argument. Same-revision equivocation by a malicious owner is outside it. Compare group codes independently when uncertain.

A finite queue cannot guarantee repair after indefinite disconnection. If 33 handoffs are missing, the last 32 alone cannot restore the chain. Obtain the predecessor from another authorized peer or start a fresh group if no evidence survives. Never extend the four-day skipped-key window to recover authority. No automatic takeover is permitted. A removed participant may retain previous messages and learn anything sent by a peer still unaware of the removal.

## Evidence and limits

The security objectives are relationship separation, hybrid authentication, forward secrecy, recovery after a fresh uncompromised turn, unsigned content, durable delivery and minimal metadata. Assume secure random generation, appropriate primitive implementations, uncompromised endpoints after recovery, protection against storage rollback and a trusted channel for sharing invitation secrets or comparing identities. Neither the relay nor a device that has copied content can be compelled to erase it. Tor is enabled by default where supported. The relay still observes destination, delivery timing, packet size class, per-door activity, retries and live flags. Optional signals and receipt timing can reveal activity to recipients. A quiet answer is traffic even with all five preferences off.

## Assessment of this draft

**Formal verification is partial.** ProVerif proved 43 queries and CryptoVerif proved 34 across 27 models. Z3 checked 76 additional obligations. No proof covers the entire app and server.

The recovery fixture used Dart encryption and the Node SQLite queue with controlled time. It exercised a delayed member, two changes of authority, a signed departure, removal, replay suppression and delivery of a new message and document. [The results report](../Turning-Keys-1.6.pdf) separates the proof results from these experiments.
