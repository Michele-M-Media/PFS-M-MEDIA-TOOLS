# Interfaccia leggera — PFS-M-MEDIA TOOLS 1.4.0

La nuova interfaccia è stata progettata per essere immediata anche per utenti non tecnici.

## Principi applicati

- apertura diretta sulla schermata **Create**;
- menu laterale con sole sei voci;
- sorgente, destinazione, formato e pulsante **Start** visibili subito;
- opzioni tecniche chiuse dentro **Advanced options**;
- colori piatti, senza trasparenze, glow o animazioni;
- logo piccolo e riconoscibile, senza sfondi grafici pesanti;
- widget nativi Tk/ttk, senza Chromium, Electron o framework web;
- motore eseguito in processi separati per non bloccare la finestra;
- riepilogo e log ridotti alle informazioni utili.

## Flusso utente principale

1. Aprire **Create**.
2. Premere **Browse source** e scegliere il file o la cartella.
3. Controllare la destinazione proposta.
4. Scegliere il tipo di pacchetto.
5. Premere **Start**.

Le impostazioni avanzate sono disponibili, ma non occupano spazio finché non vengono aperte.

## Prestazioni

L'interfaccia non usa trasparenze, shader, video, animazioni continue o rendering web. Il logo viene caricato una sola volta e ridimensionato a una piccola bitmap. La coda e il log vengono aggiornati con normali eventi Tk.

La configurazione PyInstaller usa `upx=False`: l'EXE può risultare leggermente più grande su disco, ma l'avvio è generalmente più affidabile e con meno falsi positivi antivirus.


## Smart Workflow 1.4

Il rilevamento automatico usa solo `Path.is_dir()` e l’estensione del file: non legge tutto il contenuto e non rallenta la selezione. I profili applicano valori ai controlli esistenti senza introdurre dipendenze. La schermata finale è un semplice `Toplevel` nativo e viene aperta soltanto per i lavori avviati con Start.
