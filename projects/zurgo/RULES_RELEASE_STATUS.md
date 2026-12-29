# Zurgo – Prüfstatus und Freigabekriterien

## Geltender Umfang

Ziel ist die Anwendung des bestehenden Python-Testers auf Zurgo.
Die Freigabe betrifft die für die Liste und den beauftragten Pool
relevante Logik. Eine allgemeine Magic-Regelengine ist kein Ziel.
B3/B4 bleiben abstrahierte Gegnerprofile. Ergänze ihre Fähigkeiten nur,
wenn eine konkrete relevante Interaktion sonst systematisch verzerrt wird.

## Bisherige Nachweise

Der Zweig des Regelaudits enthält 151 bestandene Tests und je zehn
abgeschlossene B3/B4-Diagnosepartien. Mehrfachziele wurden zusätzlich
geprüft. Die Diagnosen belegen einen ausführbaren Pfad, keine belastbare
Deckstärke. Die vorhandenen Nachweise bleiben ihrem Versionsstand zugeordnet.

`card_evaluation_ready` bleibt vorerst false. Diese Dokumentänderung
erteilt keine technische Freigabe.

## Nächste Prüfung

1. Für jede relevante Fähigkeit Kosten, Bedingungen, Ziele, Zeitpunkt und
   Folgen im tatsächlichen Spielpfad prüfen. Positive und negative Fälle
   sowie gegebenenfalls Mehrfachziele und Zonenwechsel abdecken.
2. Reaktionsfenster, Schutz, Trigger und Kampfziele dort ergänzen, wo sie
   Zurgo oder die beauftragten Karten beeinflussen. Konkrete Szenarien
   gegen vorhandene B3/B4-Profile prüfen. Allgemeine Prioritätsrunden,
   Zonenverwaltung oder gegnerische Fähigkeiten nur bei nachgewiesenem
   Bedarf erweitern.
3. Pilotwahl bei Manareserven, Opfern, zusätzlichen Kämpfen, Zielen und
   Kartenwahl gegen legale Alternativen prüfen. Verbleibende Annahmen
   und ihren möglichen Einfluss auf die Bewertung dokumentieren.
4. Preflight, betroffene Tests und Regressionen ausführen. Nach Änderungen
   die B3/B4-Diagnose wiederholen. Freigabe erst nach Nachweis der
   relevanten Fähigkeiten und ohne ungelöste wesentliche Verzerrung.

N300 bleibt einem gesonderten Auftrag vorbehalten. Eine Testzahl,
Oracle-Abgleich oder ein gefülltes Register allein genügt nicht.
