# Reproduce the Turning Keys 1.6 results

Start with the [paper](../Turning-Keys-1.6.pdf), the [specification used in the study](turning-keys-1.6.md) or the [results by model](RESULTS.md). The paper and model results describe a particular design and two recorded source snapshots. Later [Nudge application changes](../docs/turning-keys-1.6.md) need their own tests.

## Run a simulation in under a minute

From the root of a checkout, use Python 3.9 or later with assertions enabled.

```sh
python3 -B verification/replay.py
```

This checks the published file hashes, explores the bounded delivery, ownership and session models, and compares the results with the original JSON. It requires only the Python standard library. The three models cover 87, 168 and 184 states respectively. The session script also tries 10,080 orderings in which two devices start a conversation at the same time.

| Question | Run or inspect | Recorded result |
| --- | --- | --- |
| Can a retry apply the same message twice in the model? What happens on an ownership conflict? | [Delivery and authority](tests/state_space.py) | [State counts and transitions](results/state-space.json) |
| What happens when both phones initiate at once? | [Session schedules](tests/session_states.py) | [Session results](results/session-states.json) |
| Can a member catch up after 30 days offline? | [Recovery fixture](tests/recovery.dart) and [SQLite relay](tests/relay.mjs) | [Two handoffs, a new message and a 600,000-byte file](results/recovery.json) |
| What if handoffs arrive out of order? | [Ownership fixture](tests/group.dart) | [873 orders, 150 rejected changes, 30 rejected replays](results/history.json) |
| What survives a queue process being killed? | [Node restart fixture](tests/crash.mjs) | [Four reopen checks](results/crash.jsonl) |

The recovery fixture supplies the binding between a member and a fresh pair of endpoints. It advances a simulated clock. The ownership fixture buffers records in the test harness. The SQLite test stops real child processes using a temporary database. None of these reproduces a phone losing power.

## Rerun the formal proofs

Use [ProVerif 2.05](https://bblanche.gitlabpages.inria.fr/proverif/) and [CryptoVerif 2.13](https://bblanche.gitlabpages.inria.fr/cryptoverif/) with their standard libraries. Put them on PATH or set `PROVERIF` and `CRYPTOVERIF` to the absolute paths of their executables.

```sh
python3 -B verification/replay.py --proofs
```

The [proof runner](tests/prove.py) checks the inventory, exit status and expected query count for every model. It rejects warnings and unproved queries. The [reachability runner](tests/witness.py) checks that 15 modeled events can actually occur. The wrapper works in a temporary directory and leaves the archived logs intact.

| Tool | Reproduced result | Read an example |
| --- | --- | --- |
| ProVerif | 43 symbolic queries across 12 models | [Handoff model](formal/handoff.pv) and [transcript](results/handoff.pv.log) |
| CryptoVerif | 34 computational queries across 15 models | [Resume model](formal/resume.cv) and [probability bounds](results/resume.cv.log) |
| ProVerif reachability | 15 witnesses | [Events reached](results/witnesses.txt) |

For a single CryptoVerif example, run `cryptoverif verification/formal/resume.cv` from the repository root. Look for five `RESULT Proved` lines. One says that the modeled receiver resumes only after authorization. The other four cover secrecy and matching sends in a two-packet exchange. This model assumes a pinned signer, correct peer selection and a specific extraction assumption. Read the [assumptions and limits](RESULTS.md) alongside the bounds.

The [summary](results/summary.txt) lists every model. The [transcripts](results/) contain the original prover output. Some queries cover the same property under different assumptions. The 77 results do not constitute a proof of the full application or a security rating.

## Reconstruct the source used for the paper

Use Git and a full clone of Nudge. The following commands create **new directories** beside this repository. You can substitute an existing local clone for `../nudge`.

```sh
git clone https://github.com/vivekshivarajkumar/nudge.git ../nudge
python3 -B verification/restore.py ../nudge ../tk-primary
python3 -B verification/restore.py ../nudge ../tk-followup --followup
```

The [restore script](restore.py) checks out [the pinned base commit](https://github.com/vivekshivarajkumar/nudge/commit/c29bd3106101f7a0c1148ed69f49d09dbf4017a7) in a separate clone. It applies [nine file changes](patches/primary.patch) to reconstruct the [primary manifest](results/snapshot.json). The follow-up adds [eight changes](patches/followup.patch) and checks the [second manifest](results/followup.json). Each manifest covers 211 files. Other files come from the base commit. The primary manifest SHA-256 begins with `7ff08d44e63e75ff`, as printed in section 11 of the paper.

### Check the implementation conditions

Use a Python environment with `z3-solver==5.5.0.0` installed.

```sh
python3 -B verification/replay.py --source ../tk-primary
python3 -B verification/replay.py --source ../tk-followup --followup
```

The [checker](tests/prove_source.py) examines selected expressions from 17 files plus modeled transitions. It checks that the premises are satisfiable before checking the conclusion. Both snapshots passed 76 obligations. Compare the [primary](results/source.json) and [follow-up](results/followup-source.json) reports. The checker does not interpret the entire Dart or JavaScript program.

### Run the Dart and SQLite simulations

The original runner uses Apple Silicon macOS, Flutter 3.50.4 with Dart 3.14.4, Rust, Node 22.16.0 and the Z3 package above. Set `FLUTTER_ROOT` to your Flutter SDK directory. With Flutter on PATH, prepare dependencies and native assets in the restored primary checkout.

```sh
(cd ../tk-primary/app && flutter pub get --enforce-lockfile && sh tool/build-tor.sh mac && flutter test --no-pub test/protocol_test.dart)
python3 -B verification/replay.py --source ../tk-primary --native "$FLUTTER_ROOT/bin/cache/dart-sdk"
```

The [fixture runner](tests/run.py) extracts the relevant code into temporary files, replaces the clock for the experiment and uses synthetic accounts. The replay checks the source hashes, recovery outcome, ownership schedules and queue restarts against the archived outputs.

## What is preserved

The [checksums](SHA256SUMS) cover the published research files, the paper, and the added replay and restoration tools. The models, test scripts, original specification and [research report](RESULTS.md) are unmodified. The patches and wrappers were created for this public reproduction. The original package's raw app and server logs, machine-specific paths and compiled tools are excluded. Section 11 and the report retain the historical test failures and limitations. For the separate app and Worker test commands, see [implementation checks](RESULTS.md#implementation-checks).
