# What Nudge implements

[Turning Keys 1.6](verification/turning-keys-1.6.md) is under review. Nudge 5.0.10 (Android build 51) uses the [1.5 wire profile](https://github.com/vivekshivarajkumar/nudge/blob/main/docs/turning-keys-1.5.md), wire value `15` and storage generation 5. The [Nudge companion document](docs/turning-keys-1.6.md) adds later application details for direct invitations, identity updates and limited media. These additions fall outside the scope of the paper’s tests.

## Recovery checklist

| Requirement | Evidence in Nudge | What remains |
| --- | --- | --- |
| Verify changes of owner in order | [Group controls](https://github.com/vivekshivarajkumar/nudge/blob/main/app/lib/core/store_groups.dart) check the signer, previous term, successor, roster and local inclusion. [Group state](https://github.com/vivekshivarajkumar/nudge/blob/main/app/lib/core/groups.dart) retains up to 32 transfers and one pending gap. | Exercise long disconnections on phones with several independent peers and reordered transfers. |
| Recover missing evidence | Peers can answer a `lost` request with retained transfers. A paused group retries synchronization on reconnect. [Integration tests](https://github.com/vivekshivarajkumar/nudge/blob/main/app/test/group_chat_test.dart) include an expired handoff after restart. | If the oldest of 33 required transfers is gone everywhere, the remaining 32 cannot bridge the gap. The [current screen](https://github.com/vivekshivarajkumar/nudge/blob/main/app/lib/chats/group_page.dart) can keep reporting a wait. It needs a clear way to explain the limit and offer a separate group without granting authority by timeout. |
| Stop on conflicting transfers | A verified conflict sets a persistent pause. [Tests](https://github.com/vivekshivarajkumar/nudge/blob/main/app/test/group_screens_test.dart) check the pause after restart. | Preserve both conflicting signed decisions across restart. The current handler keeps the earlier transfer and sets a flag without retaining the second record. |
| Resume eligible deliveries | The app tracks recipient progress separately. Integration tests include a stalled recipient while another completes a file. | Test process death on devices during writes, retries and acknowledgements, including background execution and storage failures. |
| Restore a trusted pair | The paper's controlled experiment delivered fresh text and a file after a simulated 30-day absence and two changes of owner. | The harness supplied the binding between the returning membership and fresh endpoints. Verify the entire path on devices without that assistance. |

## How to read the evidence

The [paper, section 11](Turning-Keys-1.6.pdf) reports 43 ProVerif queries, 34 CryptoVerif results across 27 models and 76 Z3 obligations. The handoff experiment used a harness buffer to exercise 873 orderings. Those counts apply to the stated models and fixtures. They give no guarantee about every application path, mobile persistence or traffic privacy. [Run the checks](verification/README.md) or inspect the [model-by-model results](verification/RESULTS.md), [original transcripts](verification/results/) and [source manifests](verification/results/snapshot.json). The public package omits raw app and server logs and compiled dependencies.

Both source snapshots were reconstructed from a pinned Nudge commit plus patches and matched all 211 recorded files each. The rerun reproduced all 77 prover queries, 15 reachability checks, the 76 Z3 checks on both snapshots, the bounded state simulations, the 30-day recovery fixture, all 873 ownership schedules and four SQLite restart cases. The original Flutter run recorded two failures. See the [test report](verification/RESULTS.md#app-and-server-execution) for the follow-up and limits.

The [Nudge tests](https://github.com/vivekshivarajkumar/nudge#tests) cover a narrower set that readers can run today. From a prepared Nudge checkout, run the following checks.

```sh
python3 conformance/membership.py
(cd app && flutter test test/protocol_test.dart test/interop_test.dart)
(cd app && flutter test test/groups_test.dart test/group_chat_test.dart test/group_screens_test.dart)
(cd server && npm test)
```

The membership model explores 60 bounded delivery schedules. The Python peer and Dart client share a primitive library and exercise one ordered session. See the [setup and evidence limits](https://github.com/vivekshivarajkumar/nudge/blob/main/docs/turning-keys-1.5.md#evidence-and-limits) before interpreting a passing run.
