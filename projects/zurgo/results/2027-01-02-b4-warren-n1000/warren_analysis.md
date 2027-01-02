# Warren Soultrader · B4 N1000

Unchanged Zurgo list. Timing is the first cast or first battlefield entry per game.

| Group | Wins / games | WR | 95% Wilson interval |
|---|---:|---:|---:|
| warren_cast · 1–4 | 4/35 | 11.43% | 4.54–25.95% |
| warren_cast · 5–6 | 8/62 | 12.9% | 6.69–23.45% |
| warren_cast · 7+ | 11/33 | 33.33% | 19.75–50.39% |
| warren_entered · 1–4 | 4/35 | 11.43% | 4.54–25.95% |
| warren_entered · 5–6 | 8/59 | 13.56% | 7.03–24.54% |
| warren_entered · 7+ | 11/33 | 33.33% | 19.75–50.39% |
| zurgo_at_entry · True | 14/75 | 18.67% | 11.46–28.93% |
| zurgo_at_entry · False | 9/52 | 17.31% | 9.38–29.73% |
| warren_sacrifice · any | 14/71 | 19.72% | 12.13–30.42% |
| warren_sacrifice · none | 9/56 | 16.07% | 8.69–27.81% |
| warren_sacrifice · attacking_token_with_zurgo | 11/44 | 25.0% | 14.57–39.44% |
| drawn · all | 27/147 | 18.37% | 12.94–25.4% |
| entered · all | 23/127 | 18.11% | 12.38–25.71% |
| overall · all | 228/1000 | 22.8% | 20.31–25.5% |

## Sacrifice and interaction observations

{
  "sacrifice_choices": [
    {
      "token": true,
      "attacking": true,
      "zurgo": true,
      "count": 104
    },
    {
      "token": true,
      "attacking": false,
      "zurgo": true,
      "count": 103
    },
    {
      "token": true,
      "attacking": false,
      "zurgo": false,
      "count": 59
    }
  ],
  "token_departures": [
    {
      "attacking": true,
      "zurgo": true,
      "delayed": true,
      "count": 103
    },
    {
      "attacking": false,
      "zurgo": true,
      "delayed": false,
      "count": 103
    },
    {
      "attacking": false,
      "zurgo": false,
      "delayed": false,
      "count": 57
    },
    {
      "attacking": false,
      "zurgo": false,
      "delayed": true,
      "count": 2
    }
  ],
  "end_combat_observations": {
    "windows": 210,
    "eligible_tokens": 123,
    "next_departure:Warren Soultrader": 103,
    "next_departure:Viscera Seer": 12,
    "next_departure:Phyrexian Altar": 7,
    "next_departure:Bolas's Citadel": 1
  }
}

Observational groups are not randomized. Later casts require surviving longer.
A token departure can queue a trigger that may not resolve before game end.
Window counts may repeat tokens and do not prove an alternative play was superior.
Logs start at entry, with earlier Warren access and main choices retained.
