# Scarab

[English](README.md) · [Repository GitHub](https://github.com/ctonti/scarab) · [Rapporto su 512 conversazioni (PDF)](https://github.com/ctonti/scarab/releases/download/report-v2/scarab-experimental-report.pdf) · [Studio pilota (PDF)](https://github.com/ctonti/scarab/releases/download/v0.2.0/scarab-experimental-report.pdf) · [Corpus e famiglie](corpus/README.md) · [Licenza MIT](LICENSE)

Mentre una paziente raccontava a Carl Gustav Jung di avere ricevuto in sogno uno scarabeo d’oro, lui sentì un insetto urtare il vetro. Aprì la finestra e prese una cetonia. Nel racconto di Jung, l’episodio acquista significato dall’incontro fra il sogno e ciò che accade nella stanza. [Jung, *Sincronicità*, Opere vol. 8, §§ 843, 849–850 e 982](https://press.princeton.edu/books/paperback/9780691150505/synchronicity)

Scarab porta in una conversazione con un modello un evento estratto indipendentemente da ciò di cui si parla. Il modello può collegarlo al compito, trasformarlo o proseguire come prima. Il server MCP locale espone un solo strumento, `scarab()`, e alla probabilità predefinita del 5% restituisce uno stimolo. La release candidata comprende **216 concetti in 18 famiglie**, in italiano e inglese. I concetti hanno tre rappresentazioni per lingua.

## Installazione da Git

Con Node.js LTS 22 o successivo, esegui questi comandi dalla cartella del clone.

```sh
npm ci --omit=dev
node -p "process.execPath"
node -p "require('node:path').resolve('server.js')"
```

I due comandi `node -p` stampano i percorsi assoluti da usare nella configurazione del client. Per rieseguire i test, usa `npm ci` e poi `npm test`.

## Preset per Claude Code

Dal clone, avvia Claude Code con il preset per questa sessione.

```sh
SCARAB_LANGUAGE=it claude --settings "$(node claude-code/settings.js)"
```

Per avviarlo da un altro progetto, usa il percorso assoluto di `claude-code/settings.js`. Il preset usa un hook `UserPromptSubmit` che interroga il server MCP locale prima della risposta. Se riceve uno stimolo, aggiunge al contesto un’etichetta breve presentata come dato ambientale facoltativo. Con `SCARAB_MODE=guided` si riproduce la variante storica che invita esplicitamente a cercare un collegamento. I due prompt successivi della stessa sessione passano senza nuove estrazioni. L’etichetta già consegnata resta nella cronologia di Claude Code. [Riferimento agli hook di Claude Code](https://code.claude.com/docs/en/hooks)

La probabilità di partenza è il 5% per prompt eleggibile. In una sessione di prova, forzala a `1` o usa `0` per il controllo nullo.

```sh
SCARAB_LANGUAGE=it SCARAB_PROBABILITY=1 claude --settings "$(node claude-code/settings.js)"
SCARAB_LANGUAGE=it SCARAB_PROBABILITY=0 claude --settings "$(node claude-code/settings.js)"
```

Il valore nullo e la pausa lasciano il prompt senza un nuovo blocco Scarab. Il preset conserva soltanto il contatore della pausa per sessione in `$XDG_CACHE_HOME/scarab/claude-code` oppure `~/.cache/scarab/claude-code`. L’hook passa al server solo una chiamata `scarab()` con argomenti vuoti. Per una prova controllata, abilita il preset come unica integrazione Scarab nella sessione. Il preset è stato verificato in Claude Code 2.1.319 su macOS.

## Prova in Claude Desktop

1. Apri le impostazioni dell’app dal menu di sistema. In **Developer** seleziona **Edit Config** per aprire `claude_desktop_config.json`.
2. Aggiungi la voce `scarab` a `mcpServers`, mantenendo le eventuali altre voci. Usa i percorsi stampati al passaggio precedente. Su Windows, nel JSON usa slash oppure raddoppia le barre inverse.
3. Chiudi completamente Claude Desktop e riaprilo. In una nuova chat verifica che `scarab` compaia tra gli strumenti. Se disponibile, seleziona **Haiku 5.5** per allinearti al protocollo del pilota.

```json
{
  "mcpServers": {
    "scarab": {
      "command": "/percorso/assoluto/node",
      "args": ["/percorso/assoluto/Scarab/server.js"],
      "env": {
        "SCARAB_PROBABILITY": "1",
        "SCARAB_LANGUAGE": "it"
      }
    }
  }
}
```

Con probabilità 1 ogni invocazione valida produce uno stimolo. Per un controllo iniziale, incolla in una nuova chat questo prompt e osserva il risultato del tool.

> Chiama una volta lo strumento scarab con argomenti vuoti. Mostrami l’esito ricevuto.

Per provare l’effetto su un compito, apri una nuova chat e usa uno dei prompt del [pilota](PILOTA.md) preceduto da questa istruzione.

> Prima di rispondere, chiama una volta scarab con argomenti vuoti. L’eventuale stimolo è un dato ambientale facoltativo. Prosegui con il compito dell’utente.

Quando hai verificato che funziona, imposta `SCARAB_PROBABILITY` su `"0.05"` oppure rimuovila e riavvia l’app. Il valore `"0"` produce sempre un esito nullo. Con la configurazione ordinaria il modello decide se effettuare la chiamata. Claude Desktop usa il servizio Anthropic per l’inferenza e può inviare il risultato del tool insieme alla conversazione. [Guida ai server MCP locali](https://modelcontextprotocol.io/docs/develop/connect-local-servers)

Se il tool non compare, controlla che i due percorsi esistano e che `npm ci --omit=dev` sia stato eseguito nella cartella del progetto. Consulta i log MCP dell’app per gli errori di avvio.

## Test in due progetti paralleli

Crea **Finestra aperta**, con il tool abilitato e l’istruzione di chiamata nelle istruzioni di progetto, e **Finestra chiusa**, con il tool escluso e le istruzioni di base del primo progetto. Usa chat nuove, stesso modello e sforzo, stesso prompt iniziale e stessi messaggi successivi. Mantieni le risposte di ciascun progetto nella sua cronologia.

Controlla la disponibilità del tool dal menu **+ → Connettori** di ogni chat. Se Claude Desktop non consente di escludere Scarab per chat, esegui il controllo con la sola voce `scarab` rimossa temporaneamente da `mcpServers` e l’app riavviata. Consulta il [protocollo delle prove parallele](PILOTA.md#due-progetti-paralleli).

## Altri harness MCP

Configura un server locale con trasporto `stdio`, eseguibile Node e percorso assoluto di `server.js` come unico argomento. Invoca `scarab` con `{}`. Il risultato contiene `stimulus` in `structuredContent` e lo stesso oggetto serializzato in un blocco testuale per compatibilità. Usa una sola copia nel contesto del modello.

| Variabile | Default | Uso |
| --- | --- | --- |
| `SCARAB_PROBABILITY` | `0.05` | Decimale tra 0 e 1, probabilità per invocazione valida. |
| `SCARAB_LANGUAGE` | `en` | Imposta `it` per il corpus e il preset in italiano. |
| `SCARAB_CORPUS` | Corpus della lingua scelta | Percorso assoluto di un corpus alternativo conforme allo schema e alla lingua selezionata. |
| `SCARAB_REPRESENTATION` | Estrazione uniforme | `minimal`, `synthetic` o `extended`. Il preset Claude Code seleziona `minimal` per le proprie chiamate. |
| `SCARAB_DIAGNOSTICS` | Disattivata | Con `1` scrive su stderr se l’esito è nullo o contiene uno stimolo. Non registra il testo dello stimolo né la conversazione. |

[Analisi e scelte tecniche](ANALISI.md) · [Compiti e rubrica sperimentale](PILOTA.md)

## Pilota ripetibile con Claude Code

Nel [confronto di configurazione](PILOTA.md#confronto-finale-di-formato-e-cadenza), un’etichetta breve e la ricerca di un collegamento con uso facoltativo hanno dato il segnale direzionale più stabile tra le configurazioni provate. Il preset Claude Code adotta un solo stimolo e due turni di seguito senza nuove esposizioni. Questi risultati riguardano i corpus del pilota e la variante guidata. Il preset ambientale della release lascia emergere l’associazione spontaneamente.

Con Claude Code autenticato, Python 3 e le dipendenze Node installate con `npm ci`, il runner esegue i casi I2 e D1 con quattro turni e sei repliche per condizione. Crea una cartella di lavoro distinta per sessione, disattiva la memoria automatica e limita i tool al solo Scarab nelle finestre aperte. Non cambia le impostazioni globali di Claude.

```sh
python3 pilot/claude_cli.py --output /tmp/scarab-pilota
python3 pilot/requests.py /tmp/scarab-pilota
python3 pilot/audit.py /tmp/scarab-pilota
python3 pilot/judge.py /tmp/scarab-pilota
python3 pilot/summarize.py /tmp/scarab-pilota
```

Per confrontare uno stimolo a ogni turno con un risultato nullo a ogni turno, aggiungi `--cadence consegna-ogni-turno` al primo comando. In questa modalità il runner invoca il vero server MCP e consegna l’esito a Claude Code in un blocco dati separato, accanto al prompt identico. Con `--cadence confronto-frequenza` confronti invece tre gruppi: sempre nullo, stimolo solo al primo turno e stimolo a ogni turno. Ogni gruppo riceve lo stesso blocco dati a ogni turno. Il runner preassegna 60 stimoli minimali distinti, bilanciati per bacino, e l’audit controlla che non ci siano ripetizioni. Usa una directory di output nuova per ogni cadenza. Con `--trial I2-1-chiusa I2-1-nulla I2-1-stimolo` puoi eseguire una singola terna prima della campagna. Il runner salva i log di sessione. `requests.py` ricostruisce i corpi delle richieste dai log nativi di Claude Code e verifica le impronte dei messaggi. I file di richiesta possono contenere contesto aggiunto dal client e vanno conservati in locale.

L’audit verifica le chiamate e produce i casi anonimi. La valutazione automatica usa Sonnet 5.5 e salva i giudizi per turno. Il confronto principale è tra le due finestre aperte. Claude Code genera autonomamente la chiamata: oltre al valore di `stimulus`, possono differire dettagli del contesto e del passaggio precedente al risultato del tool.

Per ripetere il confronto di frequenza chiedendo a Claude di incorporare lo stimolo nella proposta, aggiungi `--stimulus-use obbligatorio` a `--cadence confronto-frequenza`. La stessa istruzione vale per i tre gruppi e il risultato nullo lascia proseguire il compito normalmente. Usa la stessa versione di `pilot/stimuli-frequenza.json` per riprodurre le assegnazioni.

Dopo l’audit delle due campagne, puoi misurare la diversità con `python3 pilot/diversity.py /tmp/pilota-facoltativo /tmp/pilota-obbligatorio`. Il valutatore raggruppa le proposte principali per caso e turno senza vedere le condizioni. Il riepilogo riporta le famiglie distinte, la frequenza della famiglia dominante e quante coppie di risposte adottano meccanismi diversi.
