# Usability-Test: Leitfaden für die Testleitung

Ziel: prüfen, ob Personalplanerinnen und Amtsleitungen die Prognosen im Dashboard ohne Hilfe
finden, richtig lesen und sicher bedienen (Anforderung der Aufgabenstellung: „Dashboard …
hinsichtlich Usability getestet").

## Methode

- **Design:** aufgabenbasierter Test mit lautem Denken, danach Fragebogen. Within-subjects, eine
  Sitzung pro Person, ca. 20 Minuten.
- **Stichprobe:** 5–8 Personen genügen, um die meisten Bedienprobleme zu finden (Nielsen &
  Landauer 1993). Ideal: Studierende Verwaltung/Public Management und mindestens eine Person aus
  dem öffentlichen Dienst.
- **Messgrößen:**
  - Aufgabenerfolg (gelöst / teilweise / nicht gelöst), selbst angegeben und von der
    Testleitung mit dem Lösungsschlüssel geprüft
  - Single Ease Question (SEQ, 1–7) nach jeder Aufgabe (Sauro & Dumas 2009)
  - System Usability Scale (SUS, 10 Items, 0–100; Brooke 1996; deutsche Fassung nach Rummel 2015)
  - Beobachtungen und Kommentare (qualitativ)
- **Einordnung SUS:** Durchschnitt vieler Studien 68 (Sauro 2011); Noten nach Sauro & Lewis
  (2016): A+ ab 84,1, A ab 78,9, B ab 72,6, C ab 62,7, D ab 51,7.

## Ablauf je Testperson

1. **Vorbereitung:** Dashboard starten (`streamlit run app/app.py`), Sprache Deutsch,
   Gesamtverwaltung, Basisszenario. Browser auf Vollbild.
2. **Begrüßung (2 Min.):** „Wir testen das Dashboard, nicht Sie. Bitte sagen Sie laut, was Sie
   denken und suchen. Ich helfe während der Aufgaben nicht."
3. **Einverständnis:** mündlich; es werden nur ein Kürzel (P01, P02 …) und die Antworten gespeichert.
4. **Aufgaben (ca. 12 Min.):** Testperson öffnet die Seite **Usability-Test**, liest Aufgabe 1,
   löst sie über das Menü oben und trägt Antwort, „Gelöst?" und SEQ ein. Dann Aufgabe 2 usw.
   Die Testleitung notiert Zeit, Umwege und Zögern.
5. **Fragebogen (3 Min.):** SUS-Fragen und Kommentar ausfüllen, **Antworten speichern**.
6. **Nachgespräch (3 Min.):** „Was war am schwersten? Was würden Sie ändern? Würden Sie dem
   Ergebnis vertrauen?"
7. Vor der nächsten Person: Seitenleiste zurück auf Basisszenario und Gesamtverwaltung,
   „Nächste Testperson" klicken.

## Lösungsschlüssel

Aus den aktuellen Prognosen berechnet (`python -m wfp.usability` schreibt ihn auch in
`reports/usability/results.md`):

| Nr. | Aufgabe | Wo im Dashboard | Erwartete Antwort |
|---|---|---|---|
| 1 | Renteneintritte 2027–2031, Gesamtverwaltung, mit Spanne | Übersicht (Kennzahl) oder Renteneintritte | 56 (Spanne 40–74) |
| 2 | Amt mit höchster Auslastung 2027 (Basisszenario) | Übersicht, Amtskacheln | Amt 50 Amt für Soziales (129 %) |
| 3 | Abgänge bis 2031 im Szenario Fachkräftemangel | Seitenleiste → Szenario, dann Übersicht | 141 (Spanne 110–171) |
| 4 | Baurecht 2031: erwartet und benötigt | Kompetenzen (Grafik oder Tabelle) | 30 erwartet (28–32), 38 benötigt |
| 5 | Ab wann wird die Leitung des Amts für Soziales frei? | Renteneintritte → Schlüsselstellen | 2029 |
| 6 | Fehler der empfohlenen Arbeitslastprognose | Arbeitslast (Tabelle unten) oder Modell und Ethik | 5,9 % |

Bewertung: „gelöst" = Antwort stimmt (bei Zahlen ±1), „teilweise" = richtige Stelle gefunden,
aber Wert oder Spanne fehlt/falsch, „nicht gelöst" = aufgegeben oder falsche Stelle.

## Auswertung

```bash
python -m wfp.usability
```

Ergebnis: `reports/usability/results.md` mit SUS-Mittelwert, Standardabweichung, 95-%-
Konfidenzintervall (t-Verteilung), Note und Adjektiv, Erfolg und SEQ je Aufgabe, Mittelwert
je SUS-Item und allen Kommentaren, dazu `sus_scores.png` und `task_success.png` für Kapitel 8.

## Quellen

- Bangor, A., Kortum, P., & Miller, J. (2009). Determining what individual SUS scores mean.
  *Journal of Usability Studies, 4*(3), 114–123.
- Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In *Usability Evaluation in
  Industry* (pp. 189–194). Taylor & Francis.
- Nielsen, J., & Landauer, T. K. (1993). A mathematical model of the finding of usability
  problems. *Proceedings of INTERCHI '93*, 206–213.
- Rummel, B. (2015). *System Usability Scale – jetzt auch auf Deutsch.* SAP User Experience Community.
- Sauro, J. (2011). *A Practical Guide to the System Usability Scale.* Measuring Usability LLC.
- Sauro, J., & Dumas, J. S. (2009). Comparison of three one-question, post-task usability
  questionnaires. *Proceedings of CHI 2009*, 1599–1608.
- Sauro, J., & Lewis, J. R. (2016). *Quantifying the User Experience* (2nd ed.). Morgan Kaufmann.
