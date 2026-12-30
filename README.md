# Turning Keys

**1.6 · Public review draft** &nbsp; · &nbsp; [Paper (PDF)](Turning-Keys-1.6.pdf) &nbsp; · &nbsp; [Specification](docs/turning-keys-1.6.md) &nbsp; · &nbsp; [Status](STATUS.md) &nbsp; · &nbsp; [Comparison](COMPARISON.md)

Turning Keys grew out of [Nudge](https://github.com/vivekshivarajkumar/nudge), a messenger for small groups. It started with a practical question. If you give two people different ways to reach you, why should joining a group give them a common account ID to compare?

The design gives each relationship its own mailbox identities and keys. Even inside a group, every pair has its own encrypted conversation. A separate membership record tells the group who belongs and who can change it.

**This is our first public draft for review.** Nudge 5.0.10 ships the [Turning Keys 1.5 wire profile](https://github.com/vivekshivarajkumar/nudge/blob/main/docs/turning-keys-1.5.md). The 1.6 draft keeps wire value `15` and adds recovery requirements. [Some are still open](STATUS.md). There is no independent audit or proof of the whole system.

## What happens when a phone comes back?

Alice goes offline. While she is away, the owner hands the group to Ben, and Ben hands it to Chen. By the time Alice returns, the relay has deleted both notices.

A member who kept the signed decisions can forward them. Alice's phone starts with the owner it already trusts, checks both handoffs in order and asks Chen for the current roster. If a required decision is missing, the phone asks other members. It cannot fill the gap by trusting whoever answers first. The old messages stay expired.

That distinction drives this draft. A phone can recover authority to participate in future conversations without keeping old message keys indefinitely.

## What we aim to protect

| Design goal | How it works | Where it stops |
| --- | --- | --- |
| Keep conversations separate | New endpoint identities for each relationship and each pair in a group | Members see their group's roster. Names, pictures, timing and reused links can connect identities. |
| Keep content private | Each recipient gets a separate encrypted copy. X-Wing combines X25519 and ML-KEM-768. Message keys advance with each send. | Recipients can copy messages. A compromised device can expose them. Recovery requires trustworthy credentials and a fresh exchange on clean devices. |
| Keep ownership accountable | Signed transfers link one owner to the next. Members can relay the original evidence. | A missing link can block administration. The design assumes an honest owner within a term. Conflicting signed transfers pause the group. |
| Limit what a relay learns | A relay queues sealed packets for mailboxes without a group directory. Nudge uses Tor by default where supported. | Destination, timing, packet size class, retries and activity remain visible. Traffic analysis is possible. |

## Read, implement or review

- [Read the paper](Turning-Keys-1.6.pdf) for the design and reported experiments. Section 11 separates model results, recovery tests and open questions.
- [Read the specification](docs/turning-keys-1.6.md) for state transitions and encodings. The Markdown includes clarifications for Nudge's current invitation, avatar and media formats.
- [See what ships](STATUS.md) and [compare design choices](COMPARISON.md) with Cwtch, Session, SimpleX, Signal, Threema, WhatsApp and Swell.
- [Build a client or describe your own application profile](PROFILES.md). This repository contains the specification and fixtures. The [reference client](https://github.com/vivekshivarajkumar/nudge/tree/main/app) and [relay](https://github.com/vivekshivarajkumar/nudge/tree/main/server) live in Nudge.

For sensitive findings, follow the [private reporting instructions](SECURITY.md). The project is available under the [MIT license](LICENSE).
