# Branch cleanup inventory – 2027-01-01

Historical inventory. The current validation and deletion recommendations are in [Branch cleanup validation](BRANCH_CLEANUP_VALIDATION_2027-01-01.md).

Main at review: `8c35b132e91d5ce90d056234208072ec85f1e5a3`. Branch tips are retained here so deleted branches can be recreated from their commit SHA. A contained branch is reachable from at least one other retained branch. Unmerged branches marked review need content reconciliation before deletion.

| Branch | Tip | Decision |
|---|---|---|
| `central-workflow-shared-rules` | `d41caa0ed69900473e4ee6696cd13126236e7449` | Merged into main; delete |
| `codex/aragorn-enduring-goldnight-20261230` | `d83d99283aedc693291610d60ff77b9d43d4ab28` | Retain pending reconciliation |
| `codex/gandalf-b3-integration` | `ddd2ce82c15063853abd2223d41bd73a2495e0d4` | Merged into main; delete |
| `codex/gandalf-legendary-aggro-v1` | `398fd3c4b63f0bf887a1582b143fffff94915a19` | Merged into main; delete |
| `codex/gandalf-optimization-review` | `a1a31c005517872d502660c290a40dde1e1052b8` | Merged into main; delete |
| `codex/gandalf-pool-diagnostics` | `7a4dacaf9e81722b039bcc2f1530b7117d56b3a3` | Merged into main; delete |
| `codex/sarkhan-b3` | `a3404af2329f17694eb331ff77de93e35367c14c` | Merged into main; delete |
| `codex/zurgo-full-integration-20261229` | `ca132ddd4e1a371b91ead5364f117c6d595ed958` | Ancestor of retained branch; delete |
| `codex/zurgo-integration` | `2d408474b0c2b945dcd8c1bce1d61b2a6cae8430` | Retain pending reconciliation |
| `codex/zurgo-land-sequential-20261231` | `a7b11f38471556d37062201fc5b92c6bc39f70d8` | Retain pending reconciliation |
| `codex/zurgo-n300-20261229` | `9adb83aec526c232923578dc7bdf018ee33266c6` | Ancestor of retained branch; delete |
| `codex/zurgo-n300-reports-20261229` | `bfe101931453d135bcb778f34332adce286946a1` | Ancestor of retained branch; delete |
| `codex/zurgo-pilot-review-20261229` | `f49232c5d642e1b3ea4720d64c03e8ed0a0fdf12` | Ancestor of retained branch; delete |
| `codex/zurgo-plausibility-review-20261229` | `36f1668abb2e22c8d442e7bbffa12d02b4995c76` | Ancestor of retained branch; delete |
| `codex/zurgo-playable-path` | `2ab6ab9783b9e710d1dd206112cb0cc4ce46e25e` | Ancestor of retained branch; delete |
| `codex/zurgo-retest-20261229` | `17e71f90fe3dff2d9adfab62a9c0ba1a667b3cd0` | Retain pending reconciliation |
| `codex/zurgo-rules-audit-20261229` | `c173c9cf1fd39b82c38aac9c6209a5e5c69c7511` | Ancestor of retained branch; delete |
| `codex/zurgo-rules-release-20261229` | `f58d739ad91967bad71254d6f5f10e9400601f6a` | Ancestor of retained branch; delete |
| `codex/zurgo-scope-alignment-20261229` | `22bebdcf1b06a28a71129a71684e89a8eababe46` | Retain pending reconciliation |
| `codex/zurgo-validated-plausibility-20261229` | `2205f2abcebbfc0c882ba4606cfab9581bfc4365` | Ancestor of retained branch; delete |
| `codex/zurgo-validation-20261229` | `d38dd97685324a8e8a0bcb718accabec126ae2a7` | Retain pending reconciliation |
| `codex/zurgo-validation-review-20261229` | `ccc99fba3f2ab710ff88bc5926fbac7f6607c0f6` | Ancestor of retained branch; delete |
| `docs/aragorn-reset-inventory-20261230` | `2fdf052dd66ed49c4c90ca192ef1d292ffb48893` | Retain pending reconciliation |
| `docs/card-implementation-scope` | `2700e044118b6113ee9f45252101399d9a4c32f5` | Merged into main; delete |
| `docs/consolidate-project-guidance` | `df3afde77310c57cb1fdbd12d7dcfc068fa0f6b6` | Merged into main; delete |
| `docs/early-game-integration` | `d5d17ee8faa15dec963c499244bc2b5bfc8767ec` | Merged into main; delete |
| `docs/jetmir-aragorn-comparison-20261230` | `6d3e7cea51b043f7275b0413196d4ec908d32b93` | Retain pending reconciliation |
| `docs/new-deck-chat-work-order` | `67ee359684407b30188761ed82a843e29dd3e6fd` | Merged into main; delete |
| `docs/zurgo-follow-up` | `0479fb9ca543ee1334eb1bbe0d7f429334ce90b5` | Merged into main; delete |
| `docs/zurgo-fresh-start` | `cdd10e1595a655f8fa80e31fc7555a330eae96cb` | Merged into main; delete |
| `docs/zurgo-handoff` | `3db8897ea417479cd04efc2f2d04923a82ffb3b1` | Merged into main; delete |
| `docs/zurgo-play-plausibility-20261229` | `83dff9804529519c18404b594acab5571b2df1cd` | Retain pending reconciliation |
| `feat/copyable-deck-shell` | `fcc5d264780a894a659ea4768810bd9c791c09a3` | Merged into main; delete |

## Policy

Work directly on main. Do not create new branches unless explicitly instructed by the user for a specific task. Verify the current head and ancestry before deletion. Do not merge divergent historical branches blindly. Review unique reports and decisions, then integrate the relevant changes into main and retire the branch. The recorded tips can be used with the GitHub create-branch API to restore a deleted ref.
