# Projektgrundsätze

Der zentrale Ablauf steht in [WORKFLOW.md](WORKFLOW.md).

Verbindlicher Stand nach der Projektklärung vom 26.12.2026. Diese Vorgaben ersetzen widersprechende frühere Architekturvorschläge; historische Befunde bleiben historische Befunde.

## Ziel und Perspektive

MTG Decktester ist eine wiederverwendbare Commander-Testengine für unterschiedliche Testdecks, mit gemeinsam genutzten Regeln und getrennten B3-/B4-Gegnerprofilen. Aragorn ist das erste Testprojekt, keine universelle Annahme. Entwicklung und Analyse erfolgen aus der Perspektive des jeweils getesteten Decks.

Das Testdeck muss korrekt funktionieren: Kartenbedingungen, Kosten, Trigger, Ziele und Folgen müssen stimmen. Der Pilot muss den Spielplan kompetent ausführen; perfekte Entscheidungen werden nicht vorausgesetzt. Fehlende Unterstützung oder systematische Fehlentscheidungen dürfen nicht als Kartenschwäche ausgegeben werden.

Gegner sind probabilistische Testinstrumente. Sie benötigen keine vollständigen Decks, Bibliotheken oder vollständige Regelengine. Vereinfachungen sind ausdrücklich erwünscht, wenn sie wenig verzerren. Details sind nötig, soweit sie relevante Wirkungen des Testdecks erhalten. Gleiche Detailtiefe aller Spieler ist kein Ziel; eine systematische Unter- oder Überbewertung von Karten durch Abstraktion ist ein zu behebendes Problem.

## Ansatzpunkte und Belastungen

Zuerst Ansatzpunkte optimieren: Ziele, Ressourcenwirkungen, Interaktionsfenster und Folgen von Störungen müssen nutzbar sein. Danach Stellschrauben für stärkere oder unterschiedliche Belastungen entwickeln. Bestehende B3-/B4-Wahrscheinlichkeiten sind zunächst Referenzbedingungen, keine unveränderlichen Wahrheiten.

Der Nutzer beobachtet aktuell zu viele Siege der Testdecks. Dies ist ein Entwicklungsanlass, noch keine neue Messung dieses Chats. Zu geringer Widerstand kann Optimierung auf reine Geschwindigkeit verengen und Schutz, Interaktion, Ausdauer oder Wiederaufbau unterbewerten. Die Ursache zuerst prüfen; keine gewünschte Siegquote durch pauschale Siegchancen, kostenlose Ressourcen oder Ergebnismanipulation erzwingen.

Wahrscheinlichkeiten dürfen anschliessend gezielt geändert werden, um etwa Combat-, Removal-, Wipe- oder Combobelastung zu untersuchen. Szenarien ausdrücklich kennzeichnen und getrennt auswerten. Ihre Ergebnisse gelten für diese Bedingungen, nicht automatisch als reale Commander-Siegquoten.

B3 und B4 unterscheiden sich durch Ressourcen, Zugriff, Geschwindigkeit, Strategien und Antwortmöglichkeiten. Relevante Kartenregeln bleiben gleich. Unterschiede dürfen nicht durch absichtlich falsches Spiel entstehen. Gemeinsame Mechaniken wiederverwenden, ohne Profilunterschiede einzuebnen.

Die Testdeckperspektive ist keine Anweisung zur gegnerischen Angriffszielwahl. Die bisherige Vorgabe bleibt bestehen: Gegner dürfen nicht pauschal ausschliesslich Aragorn angreifen. Vollständige realistische Tischpolitik ist ebenso wenig ein Selbstzweck. Änderungen der Zielpolitik separat begründen und besprechen.

## Karten, Decks und Struktur

Wiederverwendbare Kartenbedingungen und Effekte möglichst im allgemeinen Teil implementieren. Beim Deckwechsel sollen eher Spielprioritäten angepasst werden, nicht dieselben Kartenregeln erneut entstehen. Deckprofile dürfen Regeln nicht überschreiben.

Karten- und deckspezifische Korrekturen im jeweiligen projects/<deck>/-Ordner dokumentieren: Problem, erwartetes Verhalten, Status, Umsetzung und Prüfnachweis. Allgemeine Kartenkorrekturen dort nachvollziehbar vermerken, ihre ausführbare Umsetzung möglichst gemeinsam halten. Deckspezifische Spielweise bleibt beim Deck. Keine parallelen Kopien derselben Kartenregel pflegen.

Die bestehende Baseline darf angepasst werden. Backups und Git-Historie stehen zur Verfügung. Eine zusätzliche eingefrorene Codekopie, neue Verzeichnisstruktur oder ein vollständiger Legacy-Umbau ist keine Pflicht. Nur Struktur schaffen, die Korrektheit, Wartbarkeit und Deckwechsel konkret verbessert. Historische Ergebnisse bleiben ihrer tatsächlichen Version zugeordnet.

Der Deckwechsel folgt [DECK_SWITCH.md](DECK_SWITCH.md). Ausschliesslich in diesem Repository arbeiten; andere Projekte nicht überschreiben.

## Arbeiten und Prüfen

Nutzen, einfachste ausreichende Umsetzung und Nebenwirkungen auf andere Decks prüfen. Wesentliche Änderungen ausserhalb des beauftragten Umfangs vorlegen. Innerhalb eines genehmigten Auftrags ohne zusätzliche Freigaben implementieren und prüfen.

Prüffragen vor Gegneränderungen:
1. Welche Fähigkeiten und Entscheidungen betrifft die Abstraktion?
2. Was wird zu wenig oder zu stark wirksam?
3. Welche minimale Darstellung erhält die relevante Wirkung?
4. Welche Nebenwirkungen entstehen für andere Karten oder Decktypen?
5. Welche positiven und negativen Situationen belegen das erwartete Verhalten?

Zuerst wenige nachvollziehbare Situationen, dann Partien. Grüne Tests und plausible Winrates allein belegen keine Modellgüte. Relevante Informationsgrenzen einhalten; kein Wissen über zukünftige Draws oder spätere Ergebnisse verwenden.

Vergleiche halten Engine, Gegnerprofile, Tischzusammensetzungen, Sitzverteilung und Seeds konstant, ausser der ausdrücklich untersuchten Veränderung. Zufallsprozesse möglichst so trennen, dass zusätzliche Aktionen nicht unnötig fremde Zufallsfolgen verschieben. Keine Modelländerung innerhalb eines Laufs.

## Messung

Standardmässig maximal 300 Partien pro Variante. Mehr nur auf direkten Nutzerbefehl. Autonom maximal 5'000 Partien pro Auftrag, bei ausdrücklich genehmigten grossen Projekten höchstens 20'000 insgesamt. Beide Grenzen gelten unabhängig. Tatsächliche Siege zählen; Remis, Rundenlimits/unvollständige Partien und technische Abbrüche getrennt ausweisen. Keine Verlustgewichtung. Under-pressure ausschliesslich anhand der im Entscheidungszeitpunkt verfügbaren Informationen.

Berichte gemäss [REPORTING.md](REPORTING.md): vollständige gemeinsame Kartenliste zuerst, Stichproben und Drawn-/Played-/T4-Winrates samt Rangsumme, Tutorzugriff separat, fehlende Werte leer. Bedingte Winrates sind keine kausalen Karteneffekte. Inkompatible Versionen nicht zusammenrechnen. Kartenhistorie und begründete OUT-Einträge bewahren.

Deck, Bracket, Budget und Optimierung werden im jeweiligen Auftrag festgelegt.
Das Ausscheiden des Testdecks zählt als Niederlage, sofern dessen Testdesign
so endet. Gegnerkalibrierungen spielen den ganzen Pod zu Ende.

## Swap-Tests und Kontingent

Das verbindliche Verfahren steht in [SWAP_TESTS.md](SWAP_TESTS.md). Erst breite Exploration, dann begründete Einschränkungen und gezielte Einzelvergleiche. Daten breit erfassen und vorhandene Ergebnisse wiederverwenden. Neue Regeln und Pilotentscheidungen sorgfältig prüfen. Zählung, Auswahl und Berichte möglichst mit bestehenden Python-Skripten erledigen. Nur einfache Ergänzungen mit erkennbarem Nutzen entwickeln. Entwicklungszeit und Chatkontingent gemeinsam berücksichtigen. Für Routineaufgaben einen mittleren Denkmodus wie 6 Luna Mittel verwenden, sofern verfügbar. Komplexe Regel- und Verzerrungsfragen bei Bedarf mit höherem Denkaufwand prüfen. Keine festen Kontingentkosten annehmen. Rohlogs gezielt filtern und kompakte Diagnosen erzeugen.

## Zusatztests

Bracket Contrast verwendet den absoluten Unterschied der separat standardisierten Effekte. Für gezielte Belastungen gilt [STRESS_TESTS.md](STRESS_TESTS.md). Stressszenarien bleiben von Referenzläufen getrennt. Nutzer-Overrides bleiben wirksam. Historische Berichte behalten ihre ursprüngliche Methode und Versionskennung.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.

## Branches

Alle Arbeiten erfolgen direkt auf `main`. Keine neuen Branches anlegen, auch keine temporären Test-, Dokumentations- oder Veröffentlichungsbranches. Bestehende Branches nur gezielt auf relevante Änderungen prüfen. Ist ein Schreibzugriff auf `main` blockiert, den Grund melden. Einen neuen Branch nicht als Umgehung verwenden. Eine ausdrückliche abweichende Nutzeranweisung gilt nur für den betreffenden Auftrag.
