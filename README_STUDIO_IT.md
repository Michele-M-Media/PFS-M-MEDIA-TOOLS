# PFS-M-MEDIA TOOLS 1.4.0 — Smart Workflow

**PFS-M-MEDIA TOOLS** è un’applicazione desktop Windows leggera basata su **MkPFS 0.0.9** per creare, verificare, ispezionare ed estrarre immagini PFS, PFSC ed exFAT.

L’interfaccia resta volutamente semplice: sorgente, destinazione e **Start** sono sempre visibili; le opzioni tecniche rimangono chiuse in **Opzioni avanzate**. Non vengono usati effetti grafici pesanti, trasparenze o animazioni.

## Novità della versione 1.4.0

- rilevamento automatico di file, cartelle e immagini `.exfat`;
- selezione automatica del flusso Cartella → `.ffpfsc` o File → `.ffpfsc`;
- destinazione suggerita automaticamente;
- profili pronti: PS5 consigliato, PS4 consigliato, Bilanciato, Veloce, Compressione massima e Senza compressione;
- controllo preventivo di sorgente, permessi di scrittura e spazio libero;
- protezione dei file già esistenti con nome numerato oppure backup `.bak`;
- riepilogo finale con dimensione, verifica, apertura cartella e copia percorso;
- pulsante **Verifica di nuovo** al termine della creazione;
- generazione opzionale di un file `.sha256`;
- coda con pausa sicura, durata, copia percorso e ripetizione di un lavoro;
- eliminazione automatica degli output incompleti dopo errore o annullamento;
- avanzamento compatto per evitare migliaia di righe duplicate;
- correzione Windows per lo stato bloccato al 100% e l’errore `cp1252`.

## Flusso consigliato

1. Apri **Create**.
2. Premi **Scegli file** oppure **Scegli cartella**.
3. Controlla la destinazione proposta.
4. Premi **Start**.

Per la maggior parte degli utenti non serve aprire **Opzioni avanzate**.

## Formati principali

- cartella → `.ffpfsc`;
- file `.exfat` o altro file immagine → `.ffpfsc`;
- cartella → `.exfat`;
- cartella → PFS raw `.ffpfs` in modalità avanzata;
- verifica e confronto con sorgente;
- estrazione completa o selettiva.

Per i backup compressi è consigliato il profilo **PS5 — Consigliato** o **Bilanciato**, con verifica finale attiva.

## SHA-256 opzionale

Attivando **Crea file di controllo SHA-256**, al termine viene generato:

```text
nomefile.ffpfsc.sha256
```

Il calcolo viene eseguito solo dopo la conversione e può richiedere qualche secondo sui file molto grandi.

## Lingue

L’inglese è la lingua predefinita, canonica e di fallback. Sono inclusi 18 cataloghi completi con **221 stringhe** ciascuno. I pacchetti esterni possono essere inseriti in:

```text
%APPDATA%\PFS-M-MEDIA-TOOLS\locales
```

## Creazione dell’EXE Windows

È consigliato Python 3.12 x64. Estrai il progetto in una cartella nuova e avvia:

```powershell
.\build_windows.bat
```

Lo script:

- seleziona automaticamente una versione Python supportata;
- crea un ambiente virtuale pulito;
- installa le dipendenze;
- esegue i test Studio;
- genera l’eseguibile.

Risultato:

```text
dist\PFS-M-MEDIA-TOOLS.exe
```

Il log completo è salvato in `build_windows.log`.

## Installer opzionale

Dopo aver creato l’EXE e installato Inno Setup 6:

```powershell
.\build_installer.ps1
```

Risultato:

```text
dist-installer\PFS-M-MEDIA-TOOLS-Setup-1.4.0.exe
```

## Avvio dal sorgente

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m mkpfs_studio
```

## Dati applicazione

Impostazioni e cronologia vengono salvate in:

```text
%APPDATA%\PFS-M-MEDIA-TOOLS
```

Le chiavi EKPFS non vengono memorizzate nella cronologia.

## Licenza

PFS-M-MEDIA TOOLS incorpora e modifica MkPFS ed è distribuito secondo GPL-3.0. Consultare `LICENSE` e `NOTICE.md`. Utilizzare il programma soltanto con contenuti e sistemi per i quali si dispone dell’autorizzazione necessaria.
