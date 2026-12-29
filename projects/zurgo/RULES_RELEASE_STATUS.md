# Regelfreigabe – offen

`card_evaluation_ready` bleibt false. Die bisherige Implementierung enthält keine vollständige Regelengine. Dieser Stand erfüllt die Freigabekriterien noch nicht.

## Änderungen

- `resolution.py` enthält Passreihenfolge mit zurückgesetzten Pässen bei Aktionen, APNAP-Sortierung und Zonenreferenzen mit Objektgenerationen.
- Die Triggerauflösung verwendet die Passreihenfolge und APNAP-Sortierung. Derzeit passen die Prioritätsinhaber im aufrufenden Pfad stets. Legale Antworten aus allen Händen und Fähigkeiten sind noch nicht in dieser Runde auswählbar.
- Der Listenpfad erfasst Zonenwechsel beim Ziehen, Ausspielen, Landspiel und beim Verlassen des Spielfelds. Die Zonenreferenzen sind noch nicht für sämtliche Ziele und Fähigkeiten verbindlich.
- Vier zusätzliche Tests prüfen die Bausteine und einen realen Commander-Zonenwechsel.

## Prüfung

`python3 -m projects.zurgo.full_preflight` bestand mit 90 Tests im kombinierten Zurgo-Paket, 7 Fixture-Tests und 52 Lab-Tests. `python3 -m projects.zurgo.full_diagnostics --out /tmp/neue-diagnose.json` wiederholte je zehn Partien. B3 endete 5/5, B4 2/8. Die Evidenz liegt in [full_diagnostic_evidence.json](full_diagnostic_evidence.json). N300 wurde nicht ausgeführt.

## Offene Freigabekriterien

1. Prioritätsrunden mit tatsächlichen legalen Aktionen, Gegenzaubern, mehreren Zielen, Zieländerungen und Ersatzeffekten verbinden. Die bestehenden synchronen Antwortpfade umgehen diese Auswahl weiterhin.
2. Kampfziele und gegnerische Fähigkeiten erweitern. Insbesondere Planeswalker und alternative Kampfziele sind im Lab-Kampf weiterhin nicht vollständig repräsentiert.
3. Zonenreferenzen für alle Karten, Kopien, Kosten, Abwürfe, Exil- und Rückkehrketten verbindlich machen. Der Ledger allein ersetzt die bisherigen Zustände noch nicht.
4. Pilotwahl gegen legale Alternativen systematisch testen und alle relevanten Fähigkeiten aller 96 Karten in gezielten Spielabläufen nachweisen. Das bisherige Register und die Diagnosen reichen dafür nicht aus.

Es gab keinen technischen Abbruch der Diagnose. Die oben genannten funktionalen Lücken verhindern die Regelfreigabe. Die bisherigen Branches und die eingereichte Deckliste bleiben unverändert.

## Weiterer Prüfstand

Mehrfachziele werden vor der Bezahlung auf Eindeutigkeit und Legalität geprüft. Bei Clever Concealment und Untimely Malfunction werden einzelne Ziele bei Auflösung erneut geprüft. Zwei zusätzliche Tests decken doppelte und zwischenzeitlich entfernte Ziele ab.

Die erneute Vorprüfung bestand mit 92 Zurgo-/Review-/Resolution-Tests, 7 Fixture-Tests und 52 Lab-Tests. Die erneuten Diagnosen endeten mit B3 5/5 und B4 2/8. Vollständige Prioritätsantworten, alternative Kampfziele, verbindliche Zonenreferenzen und der vollständige Fähigkeitsnachweis bleiben offen. Die Freigabe bleibt gesperrt.
