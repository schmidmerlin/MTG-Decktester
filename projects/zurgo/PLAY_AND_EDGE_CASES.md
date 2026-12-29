# Zurgo – Übergabe für die nächste Spiel- und Kartenprüfung

Basis ist der erste N300-Lauf auf `codex/zurgo-n300-20261229`.
Diese Übergabe enthält Prüfaufträge und Hypothesen. Sie belegt keine
neuen Testergebnisse. Bestehende gemeinsame Engine und B3/B4-Gegnerprofile
unverändert lassen. Änderungen im Zurgo-Projekt vornehmen. Keine
Decklistenänderung oder neue N300-Serie ohne Auftrag.

## 1. Spielplan und Entscheidungen

Früh Mana und günstige Angriffsauslöser aufbauen. Zurgo möglichst etwa
Runde 3 spielen, sofern Manafarben, Schutz und Folgezug es erlauben.
Angreifen ist eine Entscheidung über Karten, Druck und Überleben.
Zurgo muss für seinen Abgangstrigger selbst weder angreifen noch im
Kampf sein. Er muss beim Auslösen auf dem Feld sein. Mobilize benötigt
hingegen den Angriff des jeweiligen Trägers. Ein bereits angreifend
erzeugter Token löst eigene Angriffsauslöser nicht nochmals aus.

Für jede Angriffsentscheidung mindestens diese Alternativen vergleichen

- Zurgo und andere Angreifer deklarieren, wenn Mobilize und Folgetrigger
  den Verlust oder Commander-Steuer rechtfertigen.
- Zurgo zurückhalten, wenn andere Angriffserzeuger den Kartenvorteil
  liefern und Zurgo als Abgangs-Engine wertvoller ist.
- Angriffe auf mehrere Gegner verteilen, wenn Treffer- oder
  Spielerschadenstrigger davon profitieren. Blocker, Lebenspunkte,
  gegnerische Bedrohungen und sichere Abschlüsse berücksichtigen.
- Opfer vor Blockern, nach Blockern und nach Schaden getrennt bewerten.
  Eine bereits geblockte Kreatur bleibt geblockt. Trampelschaden und
  fehlende Blocker gesondert behandeln. Schutz und gegnerische Antworten
  nur anhand verfügbarer Informationen einschätzen.

## 2. Zurgo, Opfer und Reconnaissance

Zurgo prüft beim Verlassen eines Kreaturentokens dessen letzten Zustand.
War er zu diesem Zeitpunkt angreifend, ziehe eine Karte. Sonst verliert
jeder Gegner 1 Leben. Lebensverlust ist kein Schaden und kein
Commander-Schaden. Auch Rückkehr auf die Hand oder Exil kann auslösen.
Phasing ist kein Verlassen. Ein nichtkreativer Schatz ist kein
Kreaturentoken. Gleichzeitige Abgänge separat zählen.

Reconnaissance kostet bei Aktivierung kein Mana und entfernt einen
angreifenden eigenen Angreifer aus dem Kampf und enttappt ihn.
Es opfert nichts. Die Aktivierung vor Schaden verhindert dessen
Kampfschaden. Nach Schaden im Endsegment des Kampfes kann der Angreifer
noch entfernt und enttappt werden. Danach ist er kein Angreifer mehr.

Gezielt diese Folgen vergleichen

1. Angreifenden Token vor Schaden opfern. Zurgo zieht, aber Schaden
   und mögliche Treffertrigger gehen verloren.
2. Schaden zufügen, danach vor Ende des Kampfes opfern. Der Token ist
   noch angreifend, Zurgo zieht. Überlebende Blocker, Erstschlag und
   verfügbare Opferkosten beachten.
3. Nach Schaden mit Reconnaissance entfernen und später opfern.
   Zurgo verursacht jetzt Lebensverlust bei allen Gegnern statt zu ziehen.
4. Mobilize-Token bis zur vorgesehenen Opferung im Endsegment behalten.
   Der Kampf ist normalerweise vorbei. Zurgo erzeugt Lebensverlust.
   Stirbt der Token vorher noch angreifend, gilt der Ziehzweig.
5. Token ohne Opfermöglichkeit behalten oder mit Reconnaissance retten,
   soweit sinnvoll. Das Enttappen allein erzeugt kein Mana.

Mana aus Opferfähigkeiten ist nur im aktuellen Schritt oder in der
aktuellen Phase nutzbar. Mana aus dem Kampf nicht für die Hauptphase
speichern. Nutzen für sofort bezahlbare Aktionen, Fähigkeiten oder
Interaktion mit dem Nutzen einer erhaltenen Kreatur vergleichen.

## 3. Mardu Siegebreaker und Kopien

Beim Eintritt kann ein anderer eigener Kreaturen-Permanent ins Exil
geschickt werden. Sein verknüpfter Status und die Rückkehr beim
Verlassen des Siegebreakers müssen stimmen. Beim Angriff entsteht für
jeden Gegner eine getappte, diesen Gegner angreifende Token-Kopie der
exilierten Karte. Die Kopien werden beim nächsten eigenen Endsegment
geopfert. Sie wurden nicht als Angreifer deklariert.

- Mit nichtlegendärer Kreatur als Vorlage testen. Mit aktivem Zurgo
  die Kopien noch im Kampf opfern und die Ziehtrigger prüfen.
  Beim regulären Opfer im Endsegment sind sie nicht mehr angreifend.
- Besonders wichtig mit Zurgo als exilierter Vorlage. Die legendären
  Kopien kommen gleichzeitig. Die Legendenregel entfernt überschüssige
  Kopien vor Priorität. Prüfen, welcher Zurgo bleibt, welche Kopien
  beim Abgang angreifend waren und welche Zurgo-Fähigkeiten das Ereignis
  anhand der letzten bekannten Informationen sehen. Nicht einfach
  pauschal pro Kopie einen garantierten Ziehtrigger buchen.
- Varianten mit ursprünglichem Zurgo zusätzlich auf dem Feld,
  Commander in der Kommandozone, entferntem Siegebreaker und
  exilierter Karte prüfen. Legendäre Kopie eines Commanders ist
  selbst kein Commander. Ein aus der Kommandozone zurückgelegter
  Commander ist kein Token.
- Exil bis zum Verlassen und Rückkehr mit neuem Objektstatus prüfen.
  Bei Entfernung des Siegebreakers vor Auflösung die verknüpften
  Fähigkeiten und gültigen Ziele prüfen.

## 4. Spätes Spiel gewinnen

Nicht nur gegnerische Lebenspunkte durch Kampf reduzieren. Bei
verstopftem Board oder wiederholtem Removal die verfügbaren Pfade
vergleichen

- Purphoros und Warleader's Call durch eigene Kreatureneintritte
  können über mehrere Gegner skalieren. Tatsächliche Trigger und
  Verhinderung beachten.
- Opfer von Kreaturentokens mit Zurgo ausserhalb des Kampfes erzeugt
  Lebensverlust bei jedem Gegner. Elas und Sephiroth können bei
  Todesereignissen zusätzlich wirken. Prüfen, ob der Zug dadurch
  tatsächlich alle verbleibenden Gegner ausschaltet.
- Opfer im Kampf mit Zurgo zieht Karten. Skullclamp kann beim Sterben
  einer ausgerüsteten Kreatur zwei weitere Karten liefern. Der
  Ausrüstungsabfall kann eine Kreatur durch Widerstandskraft 0
  auf den Friedhof schicken und ist kein Opfern.
- Goblin Bombardment kann Schaden gezielt verteilen. Altäre und
  Warren Soultrader liefern Ressourcen und keinen unmittelbaren
  Schaden. Kosten und anschliessende Verwendbarkeit berücksichtigen.
- Aurelia und andere zusätzliche Kämpfe mit Angriffstriggern kombinieren.
  Mobilize und Kopien werden bei einem neuen erklärten Angriff erneut
  berücksichtigt. Ein zusätzlicher Kampf erzeugt keine zusätzliche
  Hauptphase. Bereits geopferte Angreifer stehen nicht mehr zur Verfügung.
- Porcelain Gallery kann die Grundwerte eigener Kreaturen stark erhöhen.
  Flug, Blocker, Schutz, gegnerische Lebenspunkte und Wiederaufbau
  nach einem Wipe berücksichtigen.

## 5. Schwierige Implementierungen und gezielte Prüfungen

Die Priorität richtet sich nach möglicher Verzerrung der Auswertung.
Die folgenden Punkte sind Prüfhypothesen, soweit nicht als konkreter
Codebefund benannt.

| Priorität | Karte / Gruppe | Prüffälle |
| --- | --- | --- |
| P0 | Zurgo, Reconnaissance, Mobilize | Letzter Angriffsstatus bei Opfer, Endsegment und Rückkehr; keine doppelte Auslösung; siehe oben. |
| P0 | Mardu Siegebreaker | Verknüpftes Exil, gleichzeitige Kopien, Legendenregel, Zurgo-Ziehzweig, vorzeitiges Entfernen. |
| P0 | Redoubled Stormsinger | Alle passenden Kreaturentokens, die in diesem Zug eingetreten sind, einschliesslich nicht angreifender. Kopien behalten kopierbare Werte. Eintritte der neu erzeugten Kopien dürfen keine rekursive Endlosschleife auslösen. |
| P0 | Hammers of Moradin | Myriad und separates Zieltappen. Kopien treten angreifend ein, deklarieren keinen Angriff und lösen Myriad nicht aus. Exil am Kampfende ist kein Opfer. |
| P0 | Caesar | Wahl, eine andere Kreatur zu opfern, danach genau zwei verschiedene Modi. Im aktuellen `resolve_attack` erscheinen bei gewähltem Opfer Token und je nach Lage zusätzlich Schaden oder Ziehen. Gegen Oracle und mit legalen Moduskombinationen prüfen. |
| P0 | Isshin, Windcrag Siege, Delney, Firebender Ascension | Auslöserursache und Quelle unterscheiden. Nur passende Fähigkeiten zusätzlich auslösen oder kopieren. Delney prüft Stärke der Kreatur. Firebender benötigt Questcounter und kann bei vier oder mehr kopieren. |
| P1 | Skullclamp, Yawgmoth, Martyr's Cause | Geeignete Ziele, Kosten, Widerstandskraft, Timing, Schutz. Skullclamp zieht beim Tod, nicht bei jedem Abgang. Martyr's Cause verhindert Schaden einer Quelle, vernichtet sie nicht. |
| P1 | Ocelot Pride, Mondrak, Belladonna Took | Stadtsegen, Lebensgewinn und Endsegment, zusätzliche Token und Kopien mit Ersatzeffekten. Für Ocelot den relevanten Zustand bei Verrechnung prüfen. Die Kopierfähigkeit berücksichtigt auch geeignete Nichtkreaturen-Token wie Schätze. Keine rekursive Erzeugung durch den eigenen Kopiereffekt. |
| P1 | Sephiroth, Ajani | Transformation und verknüpfte Fähigkeiten, Zählung je Zug, andere Kreaturen bzw. Katzen, Emblem, Loyalität und legal gewählte Ziele. |
| P1 | Dollmaker's Shop / Porcelain Gallery | Türen, sorcery timing, Toy-Bedingung und dynamische Grundwerte. |
| P1 | Grim Hireling, Face-Breaker, Pitiless Plunderer | Treffer je Spieler und Todesereignisse korrekt zählen. Schätze sind Artefakttokens, nicht automatisch Kreaturen. Face-Breaker erlaubt nur zeitlich begrenztes Spielen. |
| P1 | Schutz und Removal | Clever Concealment, Teferi's Protection, Deflecting Swat, Untimely Malfunction, Boros Charm und Flawless Maneuver. Phasing, Ziele, Commander-Bedingung, Kosten und verbleibende Wirkung prüfen. |
| P2 | Land- und Manafähigkeiten | Arena of Glory, Shizo, Sokenzan, Eiganjo, Minas Tirith, MDFCs und Fetchländer. Eintritt, Farben, Kosten, zeitliche Nutzung und tatsächliche Handkarten prüfen. |

## 6. Pilot und Abnahme

Zuerst gezielte Zustände über den echten Zurgo-Spielpfad aufbauen.
Jeden Fall mit und ohne Zurgo, freiem oder gebundenem Mana und relevanten
Blockern prüfen. Erwarte konkrete Zustandsänderungen, Kartenanzahl,
Lebenspunkte, Tokenstatus, Zonen und Ereignisreihenfolge.

Danach kurze reproduzierbare B3/B4-Diagnosen mit festen Seeds ansehen.
Pro Entscheidung verfügbare Alternativen, Kosten, gewählte Aktion,
verpasste Trigger und Nutzen protokollieren. Keine Kenntnis zukünftiger
Draws verwenden. Besonders Niederlagen mit ungenutztem Schutz,
unverbrauchten Schätzen oder überlebenden Opfermöglichkeiten prüfen.

Im N300-Bericht stehen 136/293 Siege gegen B3 und 47/297 gegen B4.
B4-Niederlagen enden im Mittel in Runde 7,86. Diese Werte begründen
Prüffragen zur frühen Stabilisierung, belegen aber keinen einzelnen
Kartenfehler. Bedingte Karten-WRs sind durch Ausspielbarkeit und
Spielzustand verzerrt.

Neue Karten zuerst im Zurgo-Projekt implementieren und testen, dann
beobachtete Fehlentscheidungen in der eigenen Pilotlogik korrigieren.
Keine Erweiterung der gemeinsamen Engine oder Gegnerprofile. Nicht
abbildbare Fälle konkret dokumentieren. Betroffene Tests und
Regressionen wiederholen. Erst danach gezielte Vergleichsläufe vorschlagen.

## 7. Konkrete Codeprüfungen

- `integration_combat.py::resolve_attack` bei Caesar: Die sichtbare
  Implementierung erzeugt nach einem Opfer Soldaten und zusätzlich entweder
  Schaden oder einen Draw. Oracle verlangt zwei verschiedene Modi aus drei.
  Moduswahl, Ziel, reflexiver Trigger und Opferentscheidung testen.
- `full_adapter.py::activate_equipment` beschränkt Skullclamp auf
  Token mit Widerstandskraft 1. Prüfen, ob wertvolle legale Nichttoken,
  veränderte Widerstandskraft und die Ausrüstungskosten angemessen
  berücksichtigt werden. Enttappen ist kein kostenloses Umrüsten.
- `integration_combat.py` bei Hammers, Redoubled und Mardu prüfen:
  Kopien, verzögertes Exil oder Opfern, neu eintretende Token und
  mehrere Angriffsphasen. Erwartete Ergebnisse pro Ereignis vergleichen.
- `integration_abilities.py::activate_extra` bei Yawgmoth und Face-Breaker:
  Entscheidungen auf legalen Zeitpunkt, tatsächlich nutzbare Ressourcen
  und alternative Opfer prüfen. Gegenfälle mit fehlendem Mana und
  wertvoller Kreatur testen.

Der nächste Chat soll zuerst die P0-Fälle reproduzieren und konkrete
Abweichungen beheben. Danach kurze feste Seeds gegen B3/B4 vergleichen.
Je Fall erwartetes Verhalten, beobachtetes Verhalten, Änderung und Test
festhalten. Bei unverändertem Verhalten keine neue Logik auf Vorrat bauen.
