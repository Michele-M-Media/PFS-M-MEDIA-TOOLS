# Smart Workflow 1.4.0

La versione 1.4.0 è stata progettata per ridurre al minimo le decisioni richieste all’utente senza aggiungere un framework grafico pesante.

## Decisioni automatiche

Quando viene scelto un percorso, il programma usa soltanto metadati economici del file system:

- cartella: propone Cartella → `.ffpfsc`;
- file `.exfat`: propone File → `.ffpfsc`;
- file PFS/PFSC o generico: propone File → `.ffpfsc`;
- la destinazione viene creata accanto alla sorgente con l’estensione corretta.

Non viene eseguita una scansione completa del contenuto durante la selezione, quindi l’interfaccia resta immediata.

## Protezione dell’output

Quando la destinazione esiste già:

- **Sì** crea un nome numerato, per esempio `game (1).ffpfsc`;
- **No** sposta il file esistente in un backup `.bak` e usa il nome originale;
- **Annulla** interrompe l’operazione.

## Controlli preflight

Prima di avviare il motore vengono controllati:

- esistenza della sorgente;
- dimensione della sorgente;
- creazione della cartella di destinazione;
- permessi reali di scrittura tramite un piccolo file temporaneo;
- spazio libero disponibile.

## Prestazioni

- GUI nativa Tk/ttk;
- nessuna animazione o trasparenza;
- processo MkPFS separato dalla GUI;
- righe di avanzamento duplicate eliminate;
- hash SHA-256 disattivato per impostazione predefinita;
- opzioni avanzate caricate nella stessa finestra ma chiuse per impostazione predefinita.
