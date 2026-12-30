# Turning Keys

Turning Keys is an end-to-end encrypted messaging protocol for private conversations and small groups. You can start a chat with an invitation link, keep a different identity with each person, and join a group without sharing a single account ID across all your chats.

[Read the paper](Turning-Keys-1.6.pdf) · [Explore the specification](docs/turning-keys-1.6.md) · [Compare other messengers](COMPARISON.md)

## One group message, two encrypted copies

Maya already chats privately with Ravi and Noor. The three of them start a group. Maya sends **“Meet at six?”** once.

Her phone makes two copies. It encrypts one for Ravi and the other for Noor. Each pair uses fresh keys and mailbox addresses for the group, separate from the ones they use in private chats.

```mermaid
flowchart LR
    M["Maya sends one message"] --> R["Encrypted for Ravi"]
    M --> N["Encrypted for Noor"]
    R --> A["Ravi reads it now"]
    N --> B["The relay holds Noor's copy"]
    B --> C["Noor reads it later"]
```

The relay is the server that holds and delivers encrypted messages. Ravi can read his copy while Noor is offline. The relay can deliver both copies without keeping a list of group members.

The cost grows with the group. In a group of 32, the sender's phone encrypts and sends 31 copies. That's why Turning Keys focuses on small groups.

## What if the owner changes while Noor is away?

Maya hands ownership to Ravi. By the time Noor reconnects, the relay has already deleted the notice. How can her phone tell who has permission to add people or change the group?

Maya digitally signed the handoff while she was still the owner. Any member who kept that signed record can pass it along. Noor's phone already knows how to verify Maya's signature, so it can check the decision even when Maya is offline.

If ownership changed several times, Noor's phone checks each handoff in order. A missing record can block recovery. **Verifying who runs the group does not bring back expired messages.**

## What stays private?

- **Message contents.** Each message gets a fresh key. When the conversation changes direction, the phones mix in new secret material using [X-Wing](docs/turning-keys-1.6.md#session-state-machine-and-packet-layout), which combines classical and post-quantum cryptography. Recipients can still save what they receive.
- **Your identity across chats.** Each relationship has its own addresses. People can still recognize you if you reuse a name, picture or invitation link.
- **Group membership.** Members can see who belongs. The relay sees destination mailboxes, timing, retries and approximate message sizes. Those patterns can reveal who talks to whom.

## Explore the project

Turning Keys is a **review draft**. Some recovery behavior still needs implementation and testing on phones. The protocol has not had an independent security audit.

- [Compare the design](COMPARISON.md) with Cwtch, Session, SimpleX, Signal, Threema, WhatsApp and Swell.
- [See what has been tested](STATUS.md), what the results cover and which questions remain open.
- [Build your own client](PROFILES.md) or define the message formats and features your app supports. [Nudge](https://github.com/vivekshivarajkumar/nudge) is the reference app and includes the relay you can run yourself.

[Report a security concern privately](SECURITY.md) · [MIT license](LICENSE)
