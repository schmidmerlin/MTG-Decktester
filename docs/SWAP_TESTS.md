# Swap-Tests

## Zweck und Umfang

Explorative Swaps erfassen breite Daten über Karten und Deckzusammensetzungen. Einschränkende Swaps prüfen anschliessend, welche Änderungen in einem eingeschränkten Suchraum besonders vielversprechend sind. Erst gezielte Einzelvergleiche erlauben Aussagen über einen konkreten Austausch. Alle Ergebnisse gelten für die dokumentierten Testbedingungen.

## 1. Explorative Swaps

- Ausgangsliste und Testboard vor dem Start registrieren. Commander bleibt separat. Aus dem Maindeck und dem verfügbaren Testboard gleich viele Karten zufällig ohne Zurücklegen ziehen und austauschen. Länder dürfen gegen Nichtländer und umgekehrt getauscht werden. Keine Kategorien, Ranglisten, geschützten Slots oder festen Paare vorgeben. Decklegalität, Farbidentität, Singleton und Deckgrösse bleiben zwingend.
- Als einfacher Startstandard gelten drei Karten hinein und drei hinaus je Variante. Die Zahl ist ein konfigurierbarer Versuchsparameter. Drei ermöglichen mehrere neue Kombinationen bei begrenzter Veränderung der Ausgangsliste. Bei kleinem Pool entsprechend weniger verwenden und dokumentieren. Falls Zusammensetzungen zu wenig streuen, in getrennt gekennzeichneten Läufen die Swapzahl anpassen. Keine heimliche Einschränkung der Auswahl.
- Jede Variante erhält eine eigene Liste und einen Hash. Gegner, Sitze, Seeds, Pilot und Engineversion dokumentieren. Zufallsauswahl und Spielzufall getrennt initialisieren. Maximal 300 Partien pro Variante. Mehrere Varianten liefern gemeinsam Kartenbeobachtungen innerhalb derselben kompatiblen Kohorte.
- Alle Partien und ihre Deckzusammensetzung erfassen, auch Niederlagen, Remis, Limits und Fehler. Pro Karte mindestens 100 natürliche Zugriffe und 40 Zugriffe bis einschliesslich eigenem Zug 4 anstreben. Beobachtungen aus allen geeigneten Partien verwenden. Bei unzureichendem N weitere zufällige Varianten im gleichen Versuchsdesign prüfen. Grenzen offen ausweisen. Keine künstliche Gleichsetzung von gezogener und gespielter Karte.
- Für jede tatsächlich vorgekommene Landanzahl, Rampanzahl und Kreaturenanzahl separat die Total-WR ausweisen. Je Anzahl gültige Partien, Siege und Unsicherheit zeigen. Zahlen aus der jeweiligen Startdeckliste ermitteln. Kategorien und Zählweise vorab festlegen. Ramp kann zugleich Kreatur sein. Kategorien daher unabhängig zählen. Ramp umfasst die vorab registrierten Mana-Beschleuniger, reguläre Länder zählen separat. Bei MDFCs die festgelegte Deckklassifikation konsistent verwenden und dokumentieren.
- Zusätzlich alle drei Karten-WRs aus REPORTING.md aus sämtlichen passenden Spielen berechnen. Beobachtungszahlen, Siege, Unsicherheit, Rangsumme, Gesamt-WR und Tutorzugriff getrennt ausweisen. Keine Baseline-only-Auswertung. Häufig gemeinsam auftretende Karten und Deckgrössenänderungen der Kategorien können die Werte verzerren. Die Auswertung liefert Hypothesen, keine isolierten Karteneffekte.

## 2. Einschränkende Swaps

- Erst nach ausreichender Exploration anhand der Daten einschränken. Zunächst breite Grenzen wie Länder gegen Länder und Nichtländer gegen Nichtländer prüfen. Landzahlen aus Phase 1 berücksichtigen, damit eine einzige Landzahl nicht vorschnell festgeschrieben wird.
- Innerhalb der Nichtländer auch schwache Karten solider Kategorien berücksichtigen. Dazu gehören Ramp, Kreaturen, Draw, Protection, Interaction und Finisher. Kandidaten mit guten Werten aus allen Kategorien aufnehmen. Nur bei ausreichender Evidenz enger auf Kategorie oder Funktion begrenzen. Kategorien und Ausschlüsse begründen.
- Zunächst zufällige Mehrfachswaps im eingeschränkten Pool durchführen, solange Wechselwirkungen oder Kandidaten unsicher sind. Danach aussichtsreiche konkrete Ein-gegen-eins-Tausche mit identischer Restliste, gepaarten Seeds, Gegnern und Sitzen prüfen. Unveränderte Vergleichsliste mitführen. Deck-WR-Differenz und Unsicherheit berichten. Kleine Unterschiede bleiben offen.
- Erfolgreiche Tausche zusammen erneut prüfen, da sich Effekte überlagern können. Keine automatische Übernahme in das Maindeck. Alle getesteten Kandidaten bleiben im Register, auch bei Ausschluss. Keine zusätzliche Simulation nur zum Erzwingen eines Siegers.

## Auswertung und Kontingent

REPORTING.md gilt in beiden Phasen. Vollständige gemeinsame Kartenliste zuerst, sortierbar und mit den dort definierten Farben für bestehende und neue Karten. Drawn-, Played- und T4-WR samt N und Rangsumme, Overall separat, Tutorzugriff separat. Fehlende Werte leer lassen. OUT nur mit Begründung und Ergebnisreferenz. Zusätzlich die drei Tabellen nach Land-, Ramp- und Kreaturenanzahl sowie Variantenübersicht mit Deck-WR und N ausgeben. Unterschiedliche Engine- oder Gegnerkonfigurationen nicht zusammenrechnen.

Python übernimmt Zufallsauswahl, Zählung und Berichte. ChatGPT konzentriert sich auf neue Regeln, auffällige Situationen und Interpretation. Bestehende Daten vor neuen Läufen prüfen. Keine vollständigen Rohlogs in den Chat laden. Zusätzliche Logik nur entwickeln, wenn sie für die Auswertung nötig ist.
