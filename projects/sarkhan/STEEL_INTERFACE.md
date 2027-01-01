# Steel Hellkite – gemeinsame Schnittstelle

Der Pilot liest `Piece.mana_value` aus dem gemeinsamen Lab-Modell. Die
Erzeugung und die Schätzwerte sind in `baseline_v06/Lab/MANA_VALUES.md`
dokumentiert. Normale Spielsteine haben Wert 0, Länder werden ausgeschlossen.
Die Schätzwerte ersetzen bei anonymen Permanents keine gedruckten Kosten.

Der Pilot sammelt die Spieler, denen diese Steel-Hellkite-Permanente in diesem
Zug Kampfschaden zugefügt hat. Er wählt ein bezahlbares X und zerstört passende
Nichtland-Permanente aller dieser Spieler. Aktivierung erfolgt höchstens einmal
pro Zug. Der Pilot aktiviert bei der ersten geeigneten Gelegenheit, spätere
Aktivierungsfenster werden vereinfacht behandelt.

Deterministische Prüfung der gemeinsamen Werte und der Übergabe
`test_mana_values.py` und
`test_review_paths.ReviewPaths.test_steel_uses_shared_values_for_all_damaged_players`.
