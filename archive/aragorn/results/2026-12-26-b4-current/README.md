# Aragorn · B4 · 2026-12-26

Aktuelle Liste aus `projects/aragorn/deck.txt`, 99 Karten plus Commander. Testboard ausgeschlossen. 300 Partien, 123 Siege, 177 Niederlagen. Keine Remis, Limits oder technischen Fehler. Alle vier Sitzpositionen je 75 Partien.

Die Gegner werden gewichtet gezogen. Der Test endet beim Ausscheiden des Piloten. Die drei Kartenwerte sind bedingte Beobachtungen und keine isolierten kausalen Karteneffekte. Keine Karte erreicht zugleich 100 Drawn und 40 T4. Daher keine belastbaren Einzelkarten-Empfehlungen.

Die Simulation verwendet den heuristischen Aragorn-Piloten aus baseline_v06 und abstrakte B4-Gegner. Flare wurde für defensive Reaktionen mit alternativen Kosten ergänzt. Die Modellierung ist unvollständig, insbesondere Priorität, Stapel und komplexe Karteneffekte. Landfähige MDFCs zählen in der Zusammensetzung als Land, Ramp und Kreaturen können sich überschneiden. Bei Ramp zählt Green Sun's Zenith als potenzielles Rampstück. Die Zusammensetzung zeigt hier nur eine Deckkonfiguration.

`report.html` enthält alle 100 Karten, `cards.csv` die vollständigen Werte samt Intervallen und `summary.json` die maschinenlesbare Auswertung. Herkunftsanker ist die aktuelle Liste, alle Karten sind bestehend. Der Commander wird nicht natürlich gezogen. Ausführungsparameter und Befehle stehen in `run.json`. Die JSONL-Rohdaten lassen sich mit diesen Befehlen regenerieren.
