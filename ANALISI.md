# Scarab — Analisi di progetto

**Design della release candidata 0.2.0 · 27 novembre 2026**

Scarab presenta a un LLM stimoli estratti da un corpus indipendente dalla conversazione. I casi d’uso principali sono analisi di idee, ideazione, progettazione e problem solving. Il [protocollo del pilota](PILOTA.md) conserva le condizioni, i prompt e le procedure delle prove precedenti.

## Origine e ipotesi teorica

Nel resoconto di Jung, una paziente racconta di aver ricevuto in sogno uno scarabeo d’oro. Mentre ne parla, una cetonia urta il vetro della finestra. Jung apre, la prende e gliela mostra. L’incontro mette nello stesso momento due serie di eventi. Jung interpreta la loro corrispondenza come significativa per la paziente e riferisce che la terapia poté proseguire. Nella sua teoria la sincronicità è una coincidenza legata dal significato fra eventi privi di un nesso causale reciproco. Jung ipotizza anche un fondamento archetipico e interpreta lo scarabeo come simbolo di rinascita. [C. G. Jung, *Synchronicity: An Acausal Connecting Principle* (1952), CW 8, §§ 843, 845–846, 849–850, 982](https://press.princeton.edu/books/paperback/9780691150505/synchronicity)

Scarab riprende tre elementi del racconto. C’è una conversazione con una traiettoria già in corso, arriva un elemento prodotto indipendentemente da quella traiettoria e un eventuale significato emerge dall’incontro. L’harness svolge il gesto di aprire la finestra e rendere visibile l’evento. Il modello decide che cosa farne, comprese le associazioni impreviste.

**Il meccanismo tecnico è una perturbazione del contesto.** Fissate lingua, configurazione ed eleggibilità del turno, il campionamento di Scarab è indipendente dal contenuto della conversazione. Se lo stimolo viene consegnato, entra nell’input effettivo del modello e può cambiare la distribuzione delle risposte. Questa seconda relazione è un’ipotesi causale che si può sottoporre a prova confrontando repliche con lo stesso contesto di partenza, con e senza stimolo. «Attrattore debole» descrive la possibilità che emergano alcune traiettorie con frequenza diversa, lasciando indeterminata la scelta del singolo ramo.

La configurazione ambientale presenta il dato e lascia emergere il collegamento. La variante guidata, usata nelle campagne precedenti, chiede di cercare un collegamento e lascia libero l’uso. Il confronto futuro può tenere fissi corpus, compito e stimolo e variare soltanto questo invito. Con i controlli `null` si stima la variabilità spontanea. La classificazione parte dalle scelte osservabili e comprende le reinterpretazioni.

## 1. Requisiti derivati dal concept

| ID | Requisito | Verifica prevista |
| --- | --- | --- |
| R1 | Il server espone un solo tool, `scarab()`, con argomenti vuoti. | Il client scopre il tool, lo invoca con `{}` e riceve un errore se aggiunge campi. |
| R2 | L’estrazione dipende solo dal corpus, dalla configurazione e dalla sequenza pseudocasuale. | L’interfaccia del motore e quella del tool escludono conversazione, identità, memoria e obiettivo. |
| R3 | Ogni invocazione valida produce al massimo uno stimolo. Il motore estrae manifestazione, bacino, elemento e intensità in quest’ordine, interrompendosi al primo esito nullo. | Test deterministici dei rami e verifica statistica delle distribuzioni configurate. |
| R4 | Il risultato valido contiene solo `stimulus`, con valore nullo o testuale. I tre livelli di intensità sono rappresentazioni dello stesso concetto. | Validazione degli schemi e controllo delle rappresentazioni prima della pubblicazione del corpus. |
| R5 | L’harness presenta deliberatamente lo stimolo come dato ambientale riconoscibile, prima della risposta. Il modello decide liberamente se usarlo nel compito. | Verifica della consegna nel contesto effettivo e prova di riconoscimento separata dalla misura dell’effetto sulle risposte. |
| R6 | Corpus e distribuzioni restano fissi per ogni campagna. La valutazione avviene fuori dal server e i suoi risultati restano fuori dal motore di estrazione. | Verifica della configurazione, dei flussi di dati e del manifest sperimentale. |
| R7 | Il server usa un corpus statico e funziona senza inferenza aggiuntiva per generare o selezionare gli stimoli. | Avvio e invocazione con sole risorse locali e configurazione fissata. |

La cecità temporale riguarda **la manifestazione tra le opportunità di estrazione**. Un controllo a ogni turno può avere cadenza fissa e produrre comunque manifestazioni imprevedibili per il modello. La variabilità del campionamento del LLM rimane una fonte distinta di variazione e va controllata con repliche.

## 2. Integrazione e ciclo di vita dello stimolo

**Lo stimolo è progettato per farsi notare.** Quando si manifesta, l’harness lo porta intenzionalmente all’attenzione del modello in un blocco identificabile. La selezione e il momento della manifestazione restano pseudocasuali e indipendenti dal contenuto della conversazione. Il modello ha libertà di scelta sull’uso dello stimolo nella risposta.

Il primo prototipo è un **server MCP locale via stdio**. Corpus, configurazione ed estrazioni risiedono nel processo avviato dal client. Claude Desktop è il primo harness della prova d’uso. L’app usa il servizio Anthropic per l’inferenza. Scarab gira sulla macchina dell’utente e può essere collegato anche a un harness MCP con inferenza locale. [Specifica MCP sui trasporti](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

| Modalità | Comportamento | Uso proposto |
| --- | --- | --- |
| Invocazione da parte del modello | Un’istruzione persistente richiede una chiamata a inizio turno. La frequenza effettiva dipende da modello e client. | Demo per verificare l’esperienza nel client MCP. |
| Invocazione da parte dell’harness | Il client di prova apre una sola opportunità per turno eleggibile e aggiunge l’esito al contesto prima della risposta. | Esperimento per controllare momento, esposizione e formato della chiamata. |

MCP definisce l’esposizione e l’invocazione dei tool. La chiamata per turno è una proprietà dell’integrazione da verificare sul client. Nell’esperimento, un turno eleggibile è un messaggio utente che avvia una nuova risposta. I passaggi interni del tool loop e le rigenerazioni della stessa prova riusano l’esito già assegnato. Timeout ed errori sono registrati dall’harness e il turno può proseguire, evitando una nuova estrazione nella stessa prova. [Specifica MCP sui tool](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

Il risultato è un oggetto con campo obbligatorio `stimulus` di tipo stringa o null. `{"stimulus":null}` è un esito valido. Errori di trasporto, corpus o schema seguono i canali di errore MCP. Il client deve verificare quale forma del risultato usa tra `structuredContent` e il corrispondente `content` testuale. Nell’esperimento si usa un’unica rappresentazione del payload nel contesto del modello. [Specifica MCP sui risultati dei tool](https://modelcontextprotocol.io/specification/2025-11-25/server/tools#tool-result)

Per la prima prova controllata, lo stimolo grezzo è visibile solo nell’inferenza del turno corrente. Nei turni successivi resta la normale cronologia delle risposte, che può già aver incorporato un’associazione. Se il client della demo conserva i risultati dei tool, questa è una differenza da registrare. Il nome e il formato del blocco rendono riconoscibile lo stimolo. Il messaggio di integrazione richiama l’attenzione sul dato e lascia al modello la scelta di come rispondere. La visibilità della chiamata nell’interfaccia dipende dal client e va verificata durante la demo.

## 3. Corpus e campionamento

La prima edizione per la release contiene **216 concetti in 18 bacini**, con 12 concetti per ciascuna delle famiglie elencate nel concept originale. L’equilibrio fra i bacini permette l’incontro anche con scene ordinarie, termini culturali e frammenti narrativi accanto a regole e strutture trasferibili. La scala di 100.000 elementi resta un orizzonte del concept. [Corpus e criteri editoriali](corpus/README.md)

- I corpus di release sono in italiano e inglese. Gli ID e i bacini coincidono fra i due file e la lingua si sceglie prima della sessione. Ogni concetto ha tre testi localizzati. Il corpus storico in italiano è conservato con il pilota.
- La versione minimale contiene una parola o un sintagma. La sintetica sviluppa un solo enunciato. L’estesa usa un breve paragrafo. Limiti di lunghezza e distribuzione dei token vanno verificati sul modello scelto.
- La redazione offline può usare uno o più LLM. Il controllo editoriale verifica deduplicazione anche tra bacini, fedeltà delle tre versioni allo stesso concetto, provenienza, attribuzioni e diritti delle citazioni. I testi devono essere fruibili come dati e privi di richieste rivolte al modello.
- Il corpus pubblicato per la prova è versionato e accompagnato da un manifest con checksum, lingua, conteggi per bacino e criteri editoriali. ID, categorie e fonti servono alla manutenzione e alla ricerca. Il modello vede solo la rappresentazione estratta.

Il motore usa estrazione con reinserimento. Le ripetizioni sono possibili e coerenti con l’indipendenza delle estrazioni. Con bacini equiprobabili, un elemento di un bacino con N elementi ha probabilità condizionata alla manifestazione pari a `1 / (numero di bacini × N)`. Se in futuro i bacini differiscono per dimensione, quelli piccoli daranno più probabilità ai singoli elementi.

### Priorità per la prossima iterazione

Il prototipo adotta il preset verificato in Claude Code. L’harness presenta un’etichetta breve, chiede di cercare un collegamento concreto e lascia al modello la scelta di usarlo. Dopo ogni manifestazione lascia due turni senza nuove esposizioni. Il motore continua a estrarre senza conoscere il compito.

La prossima modifica da valutare riguarda il corpus. Per il gruppo sperimentale, selezionare concetti capaci di suggerire associazioni fra ambiti. Per ogni candidato si possono annotare offline alcuni trasferimenti possibili. Sono esempi per la revisione editoriale. Il modello riceve l’etichetta estratta ed è libero di reinterpretarla, applicarla oppure lasciarla cadere.

«Meccanismo a cricchetto» offre un esempio. Nelle consegne tra turni ha introdotto la regola di aggiungere la nuova azione conservando la precedente. «Collo di bottiglia», nel laboratorio di riparazioni, ha suggerito una direzione già emersa nel controllo. La prossima valutazione parte da ciò che cambia nel compito, con una lettura in cieco sia delle coppie esposto–`null` sia delle coppie `null`–`null`. Una lettura separata cerca legami plausibili con lo stimolo, comprese le reinterpretazioni. La persistenza indica se la scelta resta visibile quando il compito evolve. [Esplorazione su quattro scenari](PILOTA.md#esplorazione-del-preset-su-quattro-scenari)

La configurazione iniziale mantiene il **5% per chiamata valida** e distribuzioni uniformi come da concept. Con una chiamata per turno, l’attesa media è di 20 turni e la probabilità di osservare almeno una manifestazione in 20 turni è del 64,2%. Se il modello effettua meno chiamate, per la demo si misurano separatamente la copertura delle chiamate e il tasso di esposizione per turno.

In uso ordinario il seed resta inaccessibile al modello. Nelle prove, la riproducibilità richiede di fissare configurazione, versione e ordine del corpus, generatore e sequenza delle invocazioni, oppure registrare in anticipo le assegnazioni delle prove. Il seed controlla le estrazioni di Scarab. Le risposte del LLM richiedono un protocollo di replica proprio.

## 4. Disegno sperimentale

### Finestra aperta e finestra chiusa

La **finestra aperta** dà al modello accesso a Scarab e introduce l’istruzione di chiamarlo. Un esito nullo appartiene a questa condizione. La **finestra chiusa** usa un progetto di controllo distinto, con il tool escluso dal contesto e l’istruzione di integrazione assente. I due progetti ricevono lo stesso contesto di partenza e la stessa sequenza predefinita di messaggi utente. Dopo il primo turno, le risposte dei modelli entrano nelle cronologie dei rispettivi progetti e possono divergere. Per attribuire una differenza a un singolo turno, si riparte invece da una cronologia comune e fissata fino a quel turno.

### Effetto dello stimolo e impatto dell’integrazione

Per evitare che il 5% renda il pilota poco informativo, la prima prova assegna esposizioni in modo controllato. Gli stimoli assegnati sono estratti prima della prova, indipendentemente dai contesti. Ogni contesto viene replicato nelle tre condizioni con ordine randomizzato e conversazioni isolate.

| Condizione | Configurazione | Confronto |
| --- | --- | --- |
| A | Finestra chiusa. | B rispetto ad A stima l’effetto dell’integrazione, incluse istruzione e chiamata nulla. |
| B | Finestra aperta, esito nullo. | C rispetto a B stima l’effetto di mostrare uno stimolo con lo stesso meccanismo di integrazione. |
| C | Finestra aperta, stimolo estratto dal corpus. | C rispetto ad A misura l’effetto complessivo quando uno stimolo è presente. |

La prova controllata assegna gli esiti fuori dal server e usa lo stesso formato di integrazione per B e C. La verifica della distribuzione del server è una prova tecnica distinta.

Il confronto C/B include l’effetto dei token aggiunti, del contenuto e della presenza di un risultato valorizzato. Una prova successiva, se il pilota mostra un segnale, può confrontare stimoli e materiale di controllo non istruttivo della stessa lunghezza, con identico posizionamento. Questa condizione serve a capire quanto contribuisce la struttura semantica del corpus. Il regime naturale al 5% si misura separatamente per stimare l’effetto per turno, la latenza, il consumo di token e la frequenza di esposizione nell’uso previsto.

### Valutazione e interpretazione

- **Misura primaria.** Identificare alla cieca quale scelta concreta cambia nelle risposte allo stesso compito. Il confronto fra coppie esposto–`null` e coppie `null`–`null` tiene conto delle differenze spontanee. Dopo aver identificato la scelta, annotare eventuali collegamenti con lo stimolo. La corrispondenza con la relazione prevista è una misura diagnostica delle campagne precedenti.
- **Persistenza.** Si contano i rami in cui la stessa struttura riappare quando la conversazione sviluppa la propria proposta senza nuovi stimoli.
- **Esposizione.** Si verifica dai log che il testo sia arrivato nel contesto. Il test di riconoscimento a scelta forzata è una misura diagnostica aggiuntiva.
- **Valutatori.** I valutatori ricevono il compito e le risposte in ordine casuale, identificate con un codice di prova. Condizione e stimolo sono occultati per quanto possibile, poiché alcune risposte possono rivelarli. Una quota è valutata da due revisori con registrazione dei disaccordi.
- **Campionamento.** Usare i casi di analisi di idee, ideazione, progettazione e problem solving del protocollo. Il set comprende un caso con soluzione verificabile per misurare gli errori in presenza di vincoli stretti. Fissare modello e configurazione, registrare le versioni disponibili e usare repliche entro ciascun contesto. Calcolare gli intervalli d’incertezza tenendo conto dei raggruppamenti per contesto.
- **Decisione.** Prima della prova confermativa, fissare il beneficio minimo, il peggioramento massimo tollerato e la dimensione del campione sulla base della variabilità osservata nel pilota. Un intervallo compatibile sia con un beneficio rilevante sia con un effetto trascurabile dà un esito inconclusivo. Confronti tra bacini e intensità sono esplorativi.

## 5. Criteri di accettazione tecnica

| Area | Condizione di accettazione |
| --- | --- |
| Contratto MCP | Il client individua un solo tool. Argomenti vuoti, risultato nullo, risultato testuale ed errore sono distinguibili dall’harness. |
| Motore | Con semi fissati o estrazioni simulate, si verificano l’ordine delle quattro decisioni, l’arresto dopo l’esito nullo e i casi limite con probabilità 0 e 1. Una simulazione con numerosità e tolleranze dichiarate verifica le frequenze attese. |
| Corpus | L’avvio rifiuta ID duplicati, bacini vuoti, rappresentazioni mancanti e configurazioni incoerenti. Gli stimoli ammessi rispettano i controlli editoriali della versione pilota. |
| Esposizione | La prova controllata mostra una sola estrazione per turno eleggibile. Il log di prova distingue l’assegnazione dalla consegna e verifica il comportamento dopo errore, timeout e rigenerazione. |
| Dati e tracciamento | Il server registra conteggi, tempi ed errori tecnici senza prompt, risposte o identità. Il runner sperimentale conserva assegnazioni, risposte e giudizi nel proprio ambiente di ricerca, usando contesti di prova e identificatori sperimentali. |

## 6. Pacchetto Git e prestazioni

Il deliverable della prima release è un repository clonabile con sorgenti, piccolo corpus incluso, configurazione d’esempio, istruzioni per Claude Desktop e un esempio generico per client MCP stdio che avviano un comando locale. Prevedere una versione taggata e documentare licenze di codice e corpus quando definite. Il percorso standard è scaricare, installare le dipendenze una volta e indicare all’harness il comando di avvio. Il supporto dichiarato segue le combinazioni di sistema operativo e client effettivamente verificate.

- **Runtime proposto.** Node.js LTS con JavaScript e SDK ufficiale MCP, dipendenze fissate e un solo comando di avvio. Il corpus statico è un file JSON validato e indicizzato in memoria all’avvio. Usare il trasporto stdio dell’SDK e tenere i log su stderr. Il server è un processo locale senza servizi di rete, database esterni, chiavi API o dipendenze dal modello. [Releases Node.js](https://nodejs.org/en/about/previous-releases) · [SDK ufficiale MCP](https://github.com/modelcontextprotocol/typescript-sdk) · [Specifica stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- **Installazione Claude Desktop.** La versione Git documenta la configurazione del processo locale con percorso esplicito. Un eventuale pacchetto `.mcpb` può semplificare l’installazione su Claude Desktop usando lo stesso server. Il primo collaudo usa la configurazione dal clone. [Guida MCP alla configurazione locale](https://modelcontextprotocol.io/docs/develop/connect-local-servers) · [Guida Claude alle estensioni locali](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
- **Compattezza.** Obiettivo iniziale di max 1 MiB per sorgenti, corpus, lockfile e configurazione distribuiti nel pacchetto applicativo, esclusi runtime Node, dipendenze installate e metadati Git. Documentare a parte dimensione installata e RSS del processo con il corpus pilota. Runner e strumenti di ricerca sono opzionali per chi installa il server.
- **Costo dei dati nel contesto.** Budget editoriale pilota proposto di 40 caratteri per la rappresentazione minimale, 180 per la sintetica e 480 per l’estesa. Misurare la distribuzione dei token e includere il costo dell’istruzione persistente e dei risultati nulli nella prova d’uso.
- **Budget di latenza.** Obiettivi tecnici iniziali sul Mac del pilota, da misurare con un client stdio locale e corpus pilota: massimo 500 ms al p95 da avvio a tool disponibile e massimo 10 ms al p95 per la chiamata a processo caldo. Per l’avvio a freddo usare 20 avvii indipendenti. Per il caldo usare almeno 1.000 invocazioni e misurare separatamente esiti nulli e manifestazioni. Registrare macchina, runtime e versione del corpus.
- **Latenza percepita.** La chiamata può avviare un passaggio aggiuntivo di inferenza anche quando il risultato è nullo. Una chiamata locale veloce copre solo il tratto MCP. Nel confronto Desktop misurare tempo al primo testo e tempo totale con e senza l’integrazione. [Flusso Anthropic di chiamata ai tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)

Il preset ambientale presenta la sola etichetta in un blocco riconoscibile. Dopo uno stimolo, l’harness lascia trascorrere due turni senza nuove esposizioni. L’estrazione nei turni eleggibili resta indipendente dal contenuto. Il 5% è il valore iniziale del prototipo per invocazione valida. Il [confronto di formato e cadenza](PILOTA.md#confronto-finale-di-formato-e-cadenza) documenta il segnale direzionale, la persistenza e il costo misurati nella variante guidata.

Per ripetere le prove con l’invito a cercare un collegamento concreto si imposta `SCARAB_MODE=guided`.

## 7. Piano storico del pilota

| Area | Scelta di partenza | Verifica prevista |
| --- | --- | --- |
| Casi d’uso e rubrica | Otto compiti in italiano e misura del contributo nuovo e utile. | Calibrare i valutatori sugli esempi e sui riferimenti ordinari del protocollo. |
| Client e modello | Claude Desktop per la prova d’uso. Haiku 5.5 per il pilota, con un runner locale via API per i confronti controllati. | Controllare disponibilità nell’account, discovery e invocazione da Desktop. Provare le continuazioni B/C via API su un caso. |
| Pacchetto | Git, Node.js LTS, corpus statico, MCP stdio. | Installazione da un clone pulito e prove di dimensione, latenza e compatibilità. |
| Corpus | 240 concetti, 12 bacini, tre intensità. | Definire i 12 bacini e congelare la prima versione editoriale prima delle prove. |
| Passaggio alla conferma | Pilota da 72 risposte. | Stimare la variabilità tra compiti, fissare beneficio minimo e perdita di qualità tollerabile prima di una prova confermativa. |

Questa tabella conserva le ipotesi iniziali. Il [README](README.md) documenta il percorso installabile della release candidata e il [pilota](PILOTA.md) riporta i risultati delle singole campagne.
