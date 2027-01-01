# Opponent permanent mana values

The shared Lab model assigns an estimated mana value at creation. This metadata is available to deck adapters in B3 and B4. It does not change opponent action selection, spending or random draws.

| Permanent | Mana value |
|---|---:|
| Land or ordinary token | 0 |
| Mana rock | 2 |
| Ordinary B3 unit | 2 |
| B4 planned unit | modeled base cost (2 or 4) |
| Engine, stax, fort, combo piece | 3 |
| Equipment | 2 |
| Jetmir / Ghalta | 4 / 12 |
| Aurelia / Y’shtola | 6 / 4 |
| Other abstract commander | 4 in B3; 3 in B4 plans |

Named combat engines use their modeled base cost. The reanimated B4 unit is assigned 4. Values are estimates except for identified cards. Commander tax, reductions, power changes and activation costs do not change mana value. Ordinary tokens have zero mana value; token copies require the copied permanent’s value to be assigned explicitly.

Steel Hellkite and similar adapters should inspect each permanent's mana_value. Nonland status, damage history, legality and ability timing remain the adapter's responsibility. The model does not provide complete opponent deck lists or exact printed costs for unnamed permanents.
