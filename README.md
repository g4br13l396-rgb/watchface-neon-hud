# Neon HUD - Watch Face (Wear OS 5, Watch Face Format v2)
Watchface personale per Xiaomi Watch 2 Pro, ispirata a un'immagine HUD neon ciano/rossa (uso personale).

Dati in tempo reale:
- ora con secondi, giorno della settimana, data e anno
- batteria (anello ciano) e battito cardiaco (anello rosso, scala 0-200 bpm; mostra due trattini finché non c'è una misura)
- passi
- calorie e distanza **stimate dai passi** (0,04 kcal e 0,75 m per passo; barre piene a 10.000 passi): Watch Face Format non fornisce questi dati
- meteo: slot complicazione "Meteo" scelto dall'editor (es. l'app meteo dell'orologio); se lasciato vuoto usa il meteo nativo di Wear OS con icona per condizione (sole, luna, nuvole, pioggia, neve, temporale) e temperatura
- **due colori personalizzabili dall'orologio** (tieni premuto il quadrante → Personalizza): "Colore principale" e "Colore secondario", 10 colori ciascuno (Ciano, Rosso, Arancione, Giallo, Verde, Lime, Blu, Viola, Rosa, Bianco)
- modalità always-on semplificata (ora e data, colori attenuati)

La grafica è disegnata in bianco (luminosità nell'alpha) e colorata sull'orologio con `tintColor`.
Grafica rigenerabile con `python3 tools/gen.py out tools/roboto_cond_semibold.ttf`
Font: Roboto Condensed (licenza OFL).

La chiave di firma è fissa (`app/debug.keystore`): gli aggiornamenti si installano con `adb install -r`.
L'APK compilato da GitHub Actions viene pubblicato sul ramo `apk` (`neonhud.apk`).
