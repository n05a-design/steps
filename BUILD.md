# SHAYE Build V1

Actions → Build All Platforms auf dem geprüften Branch starten. Auswahl all, Windows, Linux oder macOS. Artefakte sind 14 Tage verfügbar. SHA256SUMS nach dem Entpacken mit sha256sum -c SHA256SUMS prüfen. Vor Freigabe Commit in build.json, Framework, Lizenzen und native Prüfquittung vergleichen. Quelltests allein qualifizieren kein Paket. Jedes heruntergeladene Paket isoliert ohne Checkout starten, offline schließen und erneut öffnen. Profil, Persistenz, Update und Deinstallation prüfen. Persönliche Abnahmen und öffentliche Veröffentlichung bleiben separat.

Windows x64 unterstützt die portable ZIP und Inno Setup. Auf Apple Silicon DMG öffnen und App in Programme kopieren oder das App-Archiv mit ditto -x -k entpacken. Entwicklungsbauten sind nicht notarisiert. Ubuntu 24.04 x86_64 mit grafischer Sitzung und Systembibliotheken für Tk verwenden. TAR.GZ im Benutzerverzeichnis entpacken und die Anwendung im entpackten Ordner starten. Für eine Desktop-Verknüpfung Exec und Icon in der desktop-Datei auf absolute lokale Pfade setzen und unter ~/.local/share/applications ablegen.

Für die Python-Fassung das Archiv des eigenen Systems entpacken. Python 3.14 mit Tk verwenden. Start.cmd oder sh Start.sh im entpackten Verzeichnis ausführen. Die Build-Werkzeuge sind nur für den Neubau erforderlich. Änderungen an Eingaben erfordern neue Prüfsummen und Paketprüfungen. Kein automatischer Wechsel des Glide-Checkpoints.

Die musikalische Release-Abnahme, unabhängige fachliche Prüfung und Rechteprüfung bleiben erforderlich. STEPS --headless --language de und den MIDI-Export zusätzlich zur grafischen Erststartprüfung ausführen.
