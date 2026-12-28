# Noncreature activity and target selection audit

## Scope

The 300 fresh games per bracket were replayed with a read-only observer. Every returned game record matched the saved extension. No new seeds, deck changes or opponent changes were used. The raw aggregate is in [targeting_audit.json](targeting_audit.json).

## Noncreature activity

The simulator does not represent every opponent spell as a card with a complete type line. Exact noncreature spell counts cannot be recovered. The following is a proxy for noncreature-like actions, not a measured count of actual spells.

| Proxy | B3 | B4 |
|---|---:|---:|
| Actions in selected noncreature categories | 3,064 | 2,827 |
| Per game, all opponents combined | 10.21 | 9.42 |
| Per final table round, approximate | 1.20 | 1.26 |

The selected categories are routine, reanimate, remove, counter, wipe, ramp, draw, gear, engine, stax, board_buff and fort, where present. B4 additionally includes combat_Assault, combat_Sword, Will and stop_combo. Generic combo and part costs are excluded because they may be abilities or creatures. The proxy may still include non-spell actions and omit spells. The round denominator is the final table round, not the number of active opponent turns. It should not be used as an empirical calibration target.

## Targeting

| Targeted removal attempts | B3 | B4 |
|---|---:|---:|
| At pilot | 444 | 248 |
| At other opponents | 382 | 41 |
| Pilot share | 53.8% | 85.8% |
| Successful pilot removals | 333 | 168 |
| Successful other removals | 239 | 37 |

An attempt is a call to targeted by an opponent. It includes attempts stopped by protection or counterplay. It does not include board wipes. The pilot is already the most common target in B3, but much less often than in B4. The models have different action rates and target restrictions.

Using a generic legal-board comparison and the model's own card scores, the pilot had the uniquely highest-scored candidate on 379 B3 and 247 B4 attempts. The pilot was targeted on 377 and 246 of those attempts respectively. This measures the model's own score, not an independent assessment of the leading player. Generic eligibility does not fully reconstruct each spell's restrictions. B3 mostly scores individual pieces; the scoring does not reliably capture the pilot's overall lead or multiple synergistic pieces.

## External evidence

Wizards' December 2026 bracket update describes B3 as Clash and B4 as High-Power. It provides expectations about speed, power and combos, without noncreature-cast quotas. See https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026

A decklist study of 1,285 old B3 and 1,335 old B4 lists reports median spot removal 5/5, wipes 2/2 and counters 1/2. The owner labels predate the December 14 bracket change. These are cards in decklists, not casts. See https://scrollvault.net/guides/commander-deck-ratios.html

Playgroup reports that card-level action data is recorded for its digital games, while paper game records lack each action. Its population is predominantly casual and mid-power. No bracket-specific noncreature cast average was found in the reviewed public material. See https://playgroup.gg/about

## Recommendation

First record actual modeled cast types, opportunity counts and targeted actions with consistent definitions across brackets. Then check whether B3 responds to a visible leading board, dangerous engines and imminent wins. Use board state and available information, with the same policy for all seats. Do not force a target share based on the eventual winner. Test changes against the unchanged reference before adopting them. No opponent parameters were changed in this audit.

To reproduce in the historical checkout described in the combined README, first run run_extension.py to produce B3.jsonl and B4.jsonl. Then run

```sh
PYTHONHASHSEED=0 python3 projects/aragorn/tests/audit_targeting.py --reference-dir /tmp/aragorn-new --out /tmp/targeting-audit.json
```
