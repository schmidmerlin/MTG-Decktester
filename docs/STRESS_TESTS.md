> Central workflow: [Commander testing workflow](WORKFLOW.md). This document provides detailed methods and historical context.

# Stresstests

## Zweck

Ein Stress Test Request ist jederzeit möglich. Er prüft gezielte Belastungen für das Testdeck und verändert keine Deckliste oder Tags automatisch. Bracket Contrast vergleicht dagegen zwei vollständige Bracket-Profile. Beides getrennt berichten.

## Festlegung vor dem Lauf

- Fragestellung, Karte oder Kartenfunktion und erwartete Wirkung aus Kartentext und Deckplan nennen.
- Referenz und genau eine veränderte Belastung definieren. Engine, Deck, Pilot, Sitze, übrige Gegnerparameter und Seedplan festhalten. Bei mehreren Änderungen den Test als kombiniertes Szenario kennzeichnen.
- Nur relevante gegnerische Wahrscheinlichkeiten oder Entscheidungsregeln ändern. Ausgangswert, neuer Wert, Zeitfenster und Bedingungen dokumentieren. Keine feste Ziel-WR vorgeben. Maximal 300 Partien je Variante, Sample Extension nur auf ausdrücklichen Auftrag unter identischen Bedingungen.
- Zuerst wenige Spielsituationen prüfen. Ein Szenarioname allein verändert keine Belastung. Keine künftigen Informationen verwenden.

## Stress Impact Report

Für jede Karte und jedes Szenario natürliche Drawn WR und WR ohne natürlichen Zugriff samt N und Siegen erfassen. Ohne natürlichen Zugriff bedeutet nicht, dass die Karte aus dem Deck entfernt wurde. Direkte Tutorzugriffe separat erfassen und für diese Auswertung kenntlich machen.

Der beobachtete Zusammenhang ist Drawn WR minus WR ohne natürlichen Zugriff. Stress Impact ist dieser Unterschied unter Stress minus derselbe Unterschied in der Referenz. Positive Werte zeigen einen unter Stress günstigeren Zusammenhang, negative einen ungünstigeren. Das ist kein Nachweis, dass die Karte den Ausgang verursacht hat.

Der Bericht zeigt nur auffällige positive und negative Karten mit ausreichendem N. Vollständige Werte und ausgeschlossene Fälle bleiben in den Daten. Die vorhandene Lab-Vorauswahl verwendet mindestens 40 Beobachtungen in jeder der vier Gruppen und einen Unterschied grösser als 5 % der Referenz-WR sowie 1,96 geschätzte Standardfehler. Das ist eine vorläufige Sichtung. Bei gepaarten Seeds, vielen Karten und kleinen Gruppen sind einfache Fehlergrenzen nicht zuverlässig. Die Lab-Auswertung ist noch kein validierter Aragorn-Stressbericht.

Drawn, Played und T4 samt N zusätzlich speichern, soweit verfügbar. Der Stress Impact Report filtert nach natürlichem Ziehen. Bei Protection, Interaction und Removal möglichst passende Gelegenheit, verfügbare Antwort, Einsatz und Erfolg getrennt protokollieren. Fehlende Ereignisse bleiben unbekannt. Keine stressbedingten Winrates ungekennzeichnet mit Referenzwerten zusammenlegen.

## Szenarien zur Besprechung

| Szenario | Gezielte Veränderung | Was geprüft wird |
|---|---|---|
| Combo Pressure | Häufigkeit früher sichtbarer Combo-Vorbereitung und tatsächlicher Versuche erhöhen | Stoppt Interaction einen Versuch und kann der Pilot danach weiterspielen? |
| Removal Pressure | Gezieltes Removal gegen relevante legale Ziele häufiger machen | Schützt Protection rechtzeitig und bleibt der Spielplan funktionsfähig? |
| Board Wipe Pressure | Boardwipes bei breitem Board oder Rückstand häufiger auslösen | Überstehen oder ersetzen Karten den Verlust des Boards? |
| Stack Pressure | Counterfenster für relevante Zauber häufiger nutzen | Sind Schutz und Gegenzauber im richtigen Fenster einsetzbar? |

Diese Szenarien sind Vorschläge. Konkrete Wahrscheinlichkeiten, Schwellen und Zielauswahl vor Umsetzung anhand bestehender Profile festlegen. Keine pauschalen Angriffe auf das Testdeck. Manaentzug, Stax und Combat Pressure erst ergänzen, wenn eine konkrete Frage durch die ersten Szenarien nicht abgedeckt wird.

## Grenzen

Einsatzgelegenheiten hängen vom Spielverlauf ab. Eine hohe Played WR kann günstige Spielsituationen widerspiegeln. Vor einer Empfehlung Kartenfunktion unabhängig von den Messwerten kurz prüfen und Drawn, Played und T4 samt N gemeinsam betrachten. Nutzer-Overrides bleiben erhalten. Bei zu wenig Daten Extension oder gezielte Prüfung vorschlagen, keinen automatischen Cut.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
