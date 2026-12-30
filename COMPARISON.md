# How Turning Keys compares

For a small group, three questions matter here. What address do you give a friend? Who holds mail while you are away? Whose evidence do you need before accepting a change of owner?

[Turning Keys 1.6](docs/turning-keys-1.6.md) combines a fresh pair of endpoints for each relationship, per-recipient delivery and a signed history of ownership transfers. The comparisons below use each project's published design. They do not measure security, reliability or implementation quality.

## Addresses and offline delivery

| Project and primary source | How people connect | Where Turning Keys differs |
| --- | --- | --- |
| [Cwtch profiles](https://docs.cwtch.im/docs/profiles/introduction/) and [technical overview](https://docs.cwtch.im/security/components/intro/) | A profile has its own Tor onion service. Direct peer conversations require both peers online. The documented server-backed group mode downloads messages and tries the group key locally. | A contact gets a fresh invitation. A relay can hold sealed messages while a peer is offline. It sees which mailbox receives each copy. |
| [Session message routing](https://github.com/session-foundation/session-docs/blob/main/session-network/session-protocol/onion-requests-and-message-routing.md) | The client looks up the recipient's Account ID, then sends an onion request to one node in a swarm. Nodes replicate the message until expiry. | Nudge uses a chosen relay with Tor enabled by default where supported. No swarm lookup is needed. Availability depends on that relay, and both peers need to use the same service. |
| [SimpleX platform](https://simplex.chat/docs/simplex.html) and [group protocol](https://simplex.chat/docs/protocol/simplex-chat.html) | Connection-specific queues avoid a global user identifier. Members establish pairwise connections in a group. | Both designs share these aims. Turning Keys distinguishes each group admission from each pair endpoint and specifies one owner with a chain of signed handoffs. |

## Group delivery and authority

| Project and primary source | Shared ground and trade-offs |
| --- | --- |
| [Threema cryptography whitepaper](https://threema.ch/press-files/cryptography_whitepaper.pdf#page=8) | Threema also manages groups on clients and encrypts separately for each recipient. Turning Keys gives every pair its own endpoints even when they already chat elsewhere. Both approaches incur work per recipient. |
| [Signal private groups](https://support.signal.org/hc/en-us/articles/360007319331-Group-chats) | Signal documents private membership, admin controls and groups of up to 1,000. Nudge caps groups at 32 and gives administrative authority to one owner at a time. If the owner leaves without a handoff, administration freezes. |
| [WhatsApp group delivery](https://engineering.fb.com/2021/07/14/security/whatsapp-multi-device/) | Meta describes sender keys for group messages. Turning Keys uses each pair's session for the content itself. A group of 32 requires 31 encrypted copies per message. |
| [Swell Protocol, draft 3](https://github.com/swellchat/swell-protocol/blob/4dec1d0b4038b3240f7f139e648aeb3c9c439d68/docs/SWELL-PROTOCOL-SPEC.md) | Swell also uses pairwise delivery and signed group state. Its draft uses one identity key per person. Turning Keys separates direct relationships, group admissions and the endpoints used inside a group. That separation adds local records to maintain and recover. |

## The trade we made

A member who misses ownership changes can ask another member for signed evidence. The peer carrying it cannot appoint an owner. That helps after the relay expires old mail, provided somebody retained the missing decisions. If the chain is gone, administration can stay unavailable. If a device loses its credentials, it needs a fresh admission.

The [implementation checklist](STATUS.md) documents where the client still falls short. There is no linked-device or backup recovery in this profile. Reusing a name, photo or link can still identify someone across conversations.
