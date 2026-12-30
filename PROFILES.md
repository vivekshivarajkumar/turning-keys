# Build with Turning Keys

A protocol profile tells two implementations exactly which encodings, features and limits they share. A saved name or avatar inside Nudge is a separate, local choice.

## Connect to Nudge

1. Read the [shipping Nudge profile](https://github.com/vivekshivarajkumar/nudge/blob/main/docs/turning-keys-1.5.md) alongside the [1.6 recovery rules](docs/turning-keys-1.6.md#recovery-rules). Use the shipping profile for compatibility. Keep wire value `15`, domain labels, ID formats and invitation syntax unchanged.
2. Follow a message through the [client](https://github.com/vivekshivarajkumar/nudge/tree/main/app/lib/core) and [relay](https://github.com/vivekshivarajkumar/nudge/tree/main/server/src). Start with the [local relay instructions](https://github.com/vivekshivarajkumar/nudge/blob/main/server/README.md) and [app build guide](https://github.com/vivekshivarajkumar/nudge#build-the-app). Use test accounts and your own server.
3. Compare your encoding with the [wire examples](conformance/vectors.json) and [presentation catalogue](conformance/catalogue.json). The examples cover the invitation, ID, group door, message ID, receipt and document. The [Python peer](https://github.com/vivekshivarajkumar/nudge/blob/main/conformance/peer.py) exercises a small direct exchange. Run the [reference checks](STATUS.md#how-to-read-the-evidence).
4. Verify both directions with a reference client. Include reconnects, duplicate deliveries, direct invitation approval, a missed handoff, a departure and media limits. Document unsupported behavior explicitly. Reject unsupported restricted attachments instead of exposing a saveable copy.

Keep local appearance choices in your client. For example, you can draw a different placeholder for missing artwork without changing an accepted avatar ID. Changing the meaning of a signed field or using a new document layout needs an agreed profile and interoperability tests. The current relay has no automatic version negotiation.

## Describe your own profile

Copy the outline below into a document in your project. Link the implementation and fixtures so other developers can reproduce your results. To propose a profile here, submit a pull request with the completed outline and examples made from synthetic data.

| Field | What to specify |
| --- | --- |
| Name, maintainer and status | Who owns the profile, where the source lives and whether it is experimental |
| Compatibility | Base specification, supported clients and relays, version identifiers and rejection rules |
| Identity and invitations | How users share invitations, compare identities and decide who can join |
| Application data | Supported message kinds, exact field layouts, size limits, expiry and unsupported features |
| Groups and recovery | Membership limits, authority changes, retained evidence and behavior when repair cannot finish |
| Privacy | Default disclosures, relay observations, local persistence and deletion limits |
| Evidence | Example encodings, positive and negative cases, tested builds, known gaps and review status |

For incompatible changes, choose a distinct protocol identifier and coordinate client, relay, invitation format, domain labels and fixtures together. Keep the experimental service isolated from Nudge traffic. A passing fixture alone does not establish compatibility.
