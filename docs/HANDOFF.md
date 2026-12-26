# Übergabe — dokumentierter Entwicklungsstand

## Aktuelle Vorgaben nach Projektklärung

Swap-Verfahren und Reporting stehen in [SWAP_TESTS.md](SWAP_TESTS.md) und [REPORTING.md](REPORTING.md). Explorative Swaps erlauben Land/Nonland-Tausch. Einschränkungen folgen erst nach breiter Auswertung. Die aktuelle Aragorn-Aufgabe umfasst keine Deckoptimierung. Frühere pauschale Einschränkungen auf Land/Nonland oder feste Kartenpaare gelten für die Exploration nicht.

Massgeblich sind [PRINCIPLES.md](PRINCIPLES.md) und die [Anweisung zum Deckwechsel](DECK_SWITCH.md). Die Bestandsprüfung ergab 35 erfolgreiche Lab-Tests und 4 Kartentests; keine neue Aragorn-Evaluation. Die folgende Arbeit ist geplant, nicht implementiert.

- Zuerst Ansatzpunkte und wirksame Folgen von Interaktion verbessern; danach Stellschrauben für höhere beziehungsweise unterschiedliche Belastungen entwickeln.
- Nutzerbeobachtung: Testdecks gewinnen aktuell zu viel; zu geringer Druck kann die Bewertung auf Geschwindigkeit verengen. Ursachen untersuchen, keine künstliche Ziel-Winrate setzen.
- Gegner dürfen zweckmässig abstrahiert bleiben; vollständige Gegnerdecks und identische Detailtiefe sind keine Anforderungen.
- Baseline darf angepasst werden. Keine Pflicht zu einem parallelen aktiven Codebestand oder umfassenden Architekturumbau. Gute, einfache Grundstruktur und wiederverwendbare Kartenregeln haben Vorrang.
- Karten- und Deckkorrekturen im Deckordner dokumentieren, allgemeine Kartenbedingungen möglichst gemeinsam implementieren; beim Deckwechsel primär Spielweise anpassen.
- Jeder Entwicklungsschritt wird mit Nutzen und Nebenwirkungen geplant und vor Umsetzung besprochen. Diese Dokumentationsaktualisierung ändert keine Engine-Regeln.

## Übernommener Stand

Ausgangspunkt: Commander_Lab_v0.6.zip. Dies ist eine experimentelle Python-Simulation, keine vollständige Forge-Regelengine. Lab enthält gemeinsamen Kern und B3/B4-Gegner; engine enthält den Aragorn-Piloten und alte benötigte Module. Vollständige Entkopplung ist NICHT abgeschlossen. Import verändert keine Spielentscheidungen und führt keine Partien aus.

Die README in baseline_v06 beschreibt den zuletzt ausgeführten Lauf (300 Spiele, 115 Siege) und Grenzen. Diese Befunde gelten für die alte Liste. Die neue Liste in projects/aragorn/deck.txt ersetzt Greaves/Éowyn durch Adeline/Flare, ist noch ungetestet und darf nicht mit alten Ergebnissen etikettiert werden. Testboard umfasst Aragorn and Arwen, Skullclamp, Greaves, Éowyn. Die Registry übernimmt auch Karten aus vorhandenen älteren Aragorn-Berichten; historische Ergebnisse sind keine aktuelle Validierung und kein Beleg für einen Ausschluss. Vollständigkeit über nicht verfügbare frühere Chats wird nicht behauptet.

## Offene Entwicklungspunkte — schrittweise Planung und Freigabe
- Individuelle persistente Mana-Artefakte; Removal entfernt genau ein legales Ziel. Kein pauschales Leeren eines Rock-Zählers.
- Gemeinsame tatsächliche Kartentypen und Removal-Legalität; explizite Typen vor Zufallsannahmen.
- B4: ausreichendes endliches, gegebenenfalls abstraktes Kartenbudget; relevante sichtbare Combo-Teile und Interaktionsfenster. Keine vollständige Gegnerbibliothek als Selbstzweck.
- B3: Combo-Bereitschaftsbonus bei erfolgreicher Störung zurücksetzen, vorhandene Teile getrennt behandeln; persistente Combat-Enabler übernehmen, nicht B4-Raten kopieren.
- Destroy, exile, bounce, phase und counter sauber unterscheiden.
- Adeline und Flare korrekt abwickeln, bevor die neue Liste getestet wird.
- Allgemeine Regeln, kartenspezifische Korrekturen und deckbezogene Entscheidungen getrennt halten. Keine versteckten Karten für Entscheidungen verwenden.

Vor Wiederaufnahme nächste Schritte besprechen. Keine Modelländerung innerhalb einer Vergleichskohorte. Maximal 300 Spiele je Variante; tatsächliche Siege, Remis und technische Abbrüche getrennt. Gegnerkalibrierung ganze Pods; Aragorn-Tests bei Aragorns Ausscheiden beenden. Für Aragorn etablierte Gegner-Auswahlgewichte verwenden; für Vergleichsläufe dieselben Seeds/Tische/Anzahlen. Kein Fokus aller Gegner ausschliesslich auf Aragorn, keine künstliche Ziel-Winrate. Keine neuen Deckoptimierungen beim Transfer.

## Archiv
Vollständiges Original inkl. Rohprotokoll verbleibt in ChatGPT Library als Commander_Lab_v0.6.zip (libfile_c46b48cfc4948191bf8bbb3d50cbcfef). Git enthält kompakte Zusammenfassungen, keine grossen Rohlogs/alten ZIPs. report06.py benötigt das archivierte aragorn06.jsonl zum erneuten Erstellen des alten Berichts. Alte Manifest-Datei nicht übernommen, da Git-Paket bewusst andere Dateien enthält. IMPORT_MANIFEST.json dokumentiert die Prüfsummen des ursprünglichen Imports. Es ist kein unveränderlicher Sollstand für spätere genehmigte Änderungen; frühere Inhalte sind über Git und Backup nachvollziehbar.
