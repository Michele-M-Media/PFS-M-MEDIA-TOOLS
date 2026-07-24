# Correzione stato al 100% su Windows — 1.3.1

La versione 1.3.0 poteva completare creazione, verifica e confronto, ma terminare con `UnicodeEncodeError` nel tentativo di stampare l’emoji finale su una console Windows `cp1252`.

La 1.3.1:

- usa output subprocesso UTF-8 sicuro;
- forza icone CLI ASCII nel processo grafico;
- sostituisce caratteri non rappresentabili invece di interrompere il lavoro;
- limita gli aggiornamenti di avanzamento duplicati;
- aggiorna immediatamente lo stato finale in Completato o Errore.

Il file prodotto dalla prova 1.3.0 ha raggiunto il confronto al 100%; è comunque consigliato verificarlo nuovamente con la schermata Verify.
