# Steel Hellkite – Schnittstelle

Der Pilot liest für zerstörbare Nichtland-Permanente des betroffenen Spielers
`piece.model_mana_value`. Der Wert muss die modellierte Manavertzahl des
Permanents abbilden, einschliesslich 0 für gewöhnliche Spielsteine. Fehlende
Werte dürfen nicht stillschweigend als 0 interpretiert werden. Die Erzeugung
gegnerischer Werte wird separat gepflegt.

Der vorhandene Test `test_card_interactions.CardInteractions.test_steel_hellkite_uses_modeled_mana_values`
prüft mit explizit gesetzten Werten die Auswahl und Zerstörung gleichwertiger
Permanente. Er prüft die Schnittstelle, noch nicht die unabhängige Erzeugung
der Werte. Vor N300 müssen Produktion und Übergabe der Werte separat
nachgewiesen werden. Eine fehlende Integration bleibt im Preflight offen.

Die derzeitige Pilotentscheidung aktiviert unmittelbar nach beobachtetem
Kampfschaden und bezahlt höchstens einmal pro Zug. Sie bildet spätere
Aktivierungsfenster nicht vollständig ab.
