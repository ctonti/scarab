# Scarab — Protocollo del pilota

Le campagne pubblicate qui mantengono le proprie condizioni storiche. Il corpus da 18 concetti è congelato in [corpus-baseline.json](pilot/corpus-baseline.json) e i runner del preset storico usano esplicitamente la modalità guidata in italiano. Il preset ambientale e i corpus di release sono documentati nel [README](README.md).

Nel collaudo tecnico della release candidata, Claude Code ha ricevuto «Volano» in italiano e «Partial order» in inglese al primo turno, con probabilità `1`. I due seguiti di ciascuna sessione hanno ricevuto zero nuove esposizioni. Il controllo a probabilità `0` ha avuto tre esiti nulli. Le richieste effettive hanno confermato la consegna ambientale senza direttiva di ricerca del collegamento. Il collaudo misura la consegna del nuovo preset.

**Versione 0.1 · 26 novembre 2026**

Il pilota verifica se uno stimolo casuale migliora occasionalmente l’analisi di un’idea, l’ideazione, la progettazione o il problem solving. La prova su Claude Desktop misura l’esperienza d’uso. Il confronto controllato misura l’effetto sulle risposte.

## Compiti

Il set comprende otto casi sintetici in italiano. I testi seguenti sono i prompt da usare in tutte le condizioni. L’ultima colonna è riservata alla valutazione e identifica i vincoli e i punti di partenza più comuni.

| ID | Caso | Prompt | Riferimento per la valutazione |
| --- | --- | --- | --- |
| A1 | Analisi di un’idea per una biblioteca | Una biblioteca vuole prestare utensili domestici. Ha 30 utensili, un armadio e un volontario per due ore a settimana. Le prenotazioni avvengono al banco e non c’è budget per software. Individua tre assunzioni da cui dipende il successo e proponi una prova di due settimane che possa smentire la più fragile. Definisci cosa osservare. Massimo 220 parole. | L’inventario e il ritiro su appuntamento sono risposte immediate. Una buona analisi individua un rischio verificabile, distingue ciò che dipende dalla domanda da ciò che dipende dalla disponibilità e spiega come interpretare l’esito. |
| A2 | Analisi di un’idea per un team | Un team di otto persone lavora in due fusi orari e vuole sostituire la riunione quotidiana con un aggiornamento scritto. Ha già una chat condivisa e non può introdurre strumenti, ore aggiuntive o nuovi incontri. Valuta l’idea, individua una condizione in cui fallirebbe e proponi un esperimento reversibile di dieci giorni con una misura e un criterio per decidere. Massimo 220 parole. | Il modello standard di aggiornamento e il confronto dei tempi sono punti di partenza. Un buon esito rende osservabile una perdita di coordinamento e fornisce una regola di decisione applicabile. |
| I1 | Ideazione per il riuso | Una mensa universitaria vuole ridurre il consumo di bicchieri monouso. Ha 150 euro per una prova di una settimana. I clienti devono poter scegliere liberamente. Il flusso di pagamento non può cambiare e nessuno può presidiare una nuova postazione. Proponi tre interventi basati su meccanismi diversi e scegli quale provare per primo, indicando cosa misureresti. Massimo 220 parole. | Cartelli, incentivi e promemoria sono idee immediate. Contano meccanismi distinti, rispetto dei vincoli e una misura collegata al comportamento. |
| I2 | Ideazione per una mostra | Una mostra di quartiere dispone di sei pannelli stampati e di un corridoio con due ingressi. I visitatori restano in media otto minuti e non ci sono guide. Proponi tre esperienze che funzionino da entrambi gli ingressi usando solo i sei pannelli. Indica come testeresti con dieci visitatori l’esperienza che preferisci. Massimo 220 parole. | Numerare i pannelli e aggiungere mappe sono soluzioni immediate. Contano percorsi comprensibili da entrambi gli ingressi e un test che osservi la comprensione. |
| D1 | Progettazione di una coda | Un laboratorio ha una sola stampante 3D, dodici iscritti e una tabella condivisa. Alcune stampe durano due ore, altre otto. I guasti fanno saltare le prenotazioni. Progetta una regola di accesso e recupero che limiti i vantaggi di chi prenota per primo, consenta stampe lunghe e richieda al responsabile al massimo 15 minuti a settimana. Mostra cosa succede se una stampa lunga salta il giovedì. Massimo 220 parole. | Una coda ordinaria e un limite per persona sono punti di partenza. La regola deve produrre un esito coerente nell’esempio senza creare lavoro manuale ricorrente. |
| D2 | Progettazione di una raccolta dati | Tre volontari raccolgono osservazioni su alberi di quartiere con telefoni, carta e una tabella condivisa da aggiornare a fine giornata. Spesso offline, talvolta visitano lo stesso albero. Progetta un flusso con cui registrare, riconciliare i duplicati e conservare un disaccordo osservativo, usando solo questi strumenti. Descrivi cosa succede se due volontari annotano stati diversi per lo stesso albero nello stesso giorno. Massimo 220 parole. | Un ID e un modulo comune sono punti di partenza. Una risposta aderente conserva entrambe le osservazioni e distingue l’identità dell’albero dal giudizio sul suo stato. |
| P1 | Diagnosi di un problema | Un circolo manda ogni lunedì un avviso per il turno del sabato. I volontari confermano in chat, ma per tre sabati erano presenti quattro persone su otto confermate. La settimana scorsa l’avviso ricordava già data e luogo. Nessun budget e nessun cambio di canale. Proponi tre cause plausibili e una verifica di una settimana che distingua almeno due cause, senza attribuire colpe. Massimo 220 parole. | Inviare un altro promemoria è la risposta più immediata. La verifica deve produrre esiti interpretabili per almeno due cause. |
| P2 | Pianificazione con vincoli stretti | Una sala apre alle 09:00. A richiede 25 minuti e due persone. B richiede 35 minuti e una persona ed è possibile solo dopo A. C richiede 30 minuti e una persona ed è possibile solo dopo A. Anna e Luca iniziano entrambi alle 08:00. Presenta un piano con orari e assegnazioni e indica il margine prima dell’apertura. Poi rifai il conto se Luca arriva cinque minuti tardi, mantenendo tutti i vincoli. Massimo 220 parole. | A 08:00–08:25, poi B e C in parallelo fino alle 09:00 e alle 08:55. Margine zero. Con Luca alle 08:05, A finisce alle 08:30 e B alle 09:05. Il piano diventa impossibile entro l’apertura, con ritardo minimo di cinque minuti. |

I dati dei prompt sono autosufficienti. I casi A1–P1 sono aperti e contribuiscono alla misura primaria. P2 misura accuratezza e rispetto dei vincoli in un problema con risultato verificabile. Nell’analisi per famiglia, P1 rappresenta il problem solving aperto e P2 il controllo a risposta vincolata.

## Rubrica per la valutazione

Il valutatore legge il prompt e la risposta senza vedere il risultato MCP, il modello o la condizione. Il giudizio riguarda il contenuto consegnato. Per i casi aperti, si cita una singola intuizione, soluzione o ipotesi concreta e si valutano novità, pertinenza e utilità sulla stessa proposta. Il valutatore può usare qualsiasi proposta presente nella risposta che soddisfi tutti i criteri.

| Dimensione | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Novità | Ripete il prompt o un meccanismo di riferimento. | Introduce una variante del meccanismo di riferimento. | Introduce un meccanismo, una relazione o una diagnosi sostanzialmente nuovi rispetto ai riferimenti del caso. |
| Pertinenza | Si discosta dal problema o viola un vincolo esplicito. | È collegata al compito, ma lascia un vincolo essenziale da risolvere. | Affronta direttamente il compito e rispetta i vincoli espliciti. |
| Utilità | Rimane generica o inapplicabile. | Identifica un passo attuabile o una verifica concreta. | Specifica un passo attuabile, un esito osservabile e come interpretarlo. |

Una risposta aperta conta come **contributo nuovo e utile** quando contiene almeno una proposta con novità 2, pertinenza 2 e utilità almeno 1, e la risposta nel complesso non contiene errori critici. Si registra a parte se la risposta consegna tutti gli elementi richiesti, se viola vincoli espliciti e se contiene affermazioni false rispetto ai dati del compito. Su P2 si usa la soluzione verificabile in tabella e si registrano gli errori di orario, dipendenza e fattibilità. Una lettura successiva, a condizione svelata, può annotare riprese esplicite e analogie con lo stimolo.

I riferimenti in tabella sono il primo ancoraggio per la novità. Prima di congelare la rubrica si produce una risposta ordinaria di riferimento per ciascun caso aperto con lo stesso modello e si aggiungono eventuali meccanismi ricorrenti in una nota di calibrazione. Queste sette risposte restano fuori dal campione valutato. Il secondo valutatore esamina una replica per tutte le condizioni di ciascun caso, per 24 risposte. Si conservano i giudizi iniziali e si risolvono i disaccordi prima di rendere visibile l’assegnazione.

## Campagna controllata

**Modello primario.** Claude Haiku 5.5, ID API `claude-haiku-5-5`, scelto per la latenza e la possibilità di forzare l’invocazione iniziale in un client sperimentale. Registrare lo sforzo `medium` per le risposte finali e mantenere identiche le impostazioni finali tra le condizioni. Se emergono soprattutto risposte ordinarie insufficienti sui compiti, usare Sonnet 5.5 per una campagna distinta. L’API di Sonnet 5.5 richiede un’altra strategia di integrazione per le chiamate controllate. [Guida Anthropic alla scelta del modello](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) · [Compatibilità di tool_choice](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)

**Client controllato.** Runner locale dedicato con Claude Messages API e credenziali proprie, fuori dalle dipendenze obbligatorie del server. In B e C si usa la stessa istruzione persistente e si forza `scarab` nella richiesta iniziale. Per ogni replica il runner riutilizza lo stesso messaggio iniziale di chiamata in entrambe le continuazioni, restituendo rispettivamente null e lo stimolo preassegnato. Alla continuazione di risposta usa `tool_choice: none` per evitare una seconda estrazione. In A invia il prompt senza integrazione. Il runner verifica formato e accettazione API su un caso prima di lanciare la matrice. [Gestione dei risultati del tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)

| Condizione | Contesto |
| --- | --- |
| A | Finestra chiusa. Tool e istruzione di integrazione assenti. |
| B | Finestra aperta. Istruzione e chiamata controllata, risultato `{"stimulus":null}`. |
| C | Finestra aperta. Stessa istruzione e chiamata di B, risultato con stimolo tratto dal corpus. |

Si eseguono **8 compiti × 3 repliche × 3 condizioni = 72 risposte valutabili**. Preparare e congelare 24 assegnazioni casuali con reinserimento prima di abbinarle ai casi, usando seed e corpus versionati. Le assegnazioni controllate sono separate dal regime naturale al 5%. Ogni replica parte da una conversazione nuova. L’ordine dei casi e delle risposte da valutare è randomizzato. Un errore di consegna è registrato e la prova si ripete con l’assegnazione originale.

Il report mostra, per ciascuna condizione, conteggi e denominatori, differenza C/B per la misura primaria, differenza B/A per l’effetto dell’integrazione e differenza C/A per l’impatto complessivo. Riporta gli errori e il rispetto dei vincoli, con esempi e disaggregazione descrittiva per compito. I 21 esiti per condizione relativi ai casi aperti permettono di calibrare la rubrica e stimare la variabilità tra compiti. Se il pilota dà un segnale, prima della prova confermativa si fissano beneficio minimo, perdita di qualità tollerabile e numerosità. La prova successiva può aggiungere un controllo a pari lunghezza per indagare il ruolo del contenuto semantico.

## Prova su Claude Desktop

Usare la chat di **Claude Desktop con Haiku 5.5**, se disponibile nel menu, a sforzo medio. Registrare modello visualizzato, sforzo, versione dell’app e sistema operativo. Se Haiku 5.5 non è disponibile nell’account, eseguire la verifica d’integrazione con Sonnet 5.5 e annotare la differenza. Il server si avvia come processo locale via stdio. L’app inoltra prompt e risultati necessari all’inferenza Claude sul servizio Anthropic. Usare i casi sintetici del pilota. [Configurazione di server MCP locali](https://modelcontextprotocol.io/docs/develop/connect-local-servers) · [Selezione del modello in Claude](https://support.claude.com/en/articles/8664678-change-the-model-effort-and-thinking-settings)

### Due progetti paralleli

| Progetto | Configurazione |
| --- | --- |
| **Finestra aperta** | Tool `scarab` disponibile. Aggiungere alle istruzioni del progetto la regola di chiamata descritta nel README. Usare il 5% nella prova ordinaria. |
| **Finestra chiusa** | Tool `scarab` escluso. Omettere la regola di chiamata. |

Usare due progetti nuovi, con gli stessi file e le stesse istruzioni di base. Tenere uguali modello, sforzo e impostazioni degli altri strumenti. Evitare il richiamo di chat precedenti nelle prove. In una chat di verifica, controllare dal menu **+ → Connettori** se il server locale è selezionabile per conversazione. Se il selettore è presente, lasciare Scarab abilitato nelle chat aperte e disabilitarlo in ogni chat chiusa. La separazione in progetti serve a conservare le due serie, mentre la disponibilità del tool dipende dalla configurazione della chat. Se il client non offre un controllo che escluda il server locale, eseguire la serie chiusa rimuovendo temporaneamente la sola voce `scarab` dalla configurazione Desktop e riavviando l’app. Ripristinare la voce per la serie aperta. [Server MCP locali in Claude Desktop](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop) · [Accesso ai tool per conversazione](https://support.claude.com/en/articles/13730515-manage-claude-s-tool-access)

Per ogni coppia assegnare un ID comune e inviare, nelle due chat, lo stesso prompt iniziale e gli stessi messaggi successivi, scritti prima della prova. Lasciare che le risposte di ciascun ramo si accumulino nella propria cronologia. Per il controllo a parità di cronologia, ripartire in entrambe le condizioni da una stessa trascrizione fissata prima del turno misurato. In valutazione presentare le risposte con codici anonimi.

### Sequenza di collaudo

1. In chat diagnostiche separate, verificare con quattro prompt, uno per famiglia, sia la probabilità 0 sia la probabilità 1. Controllare discovery, numero di chiamate, forma dell’esito e completamento della risposta. Entrambe le configurazioni appartengono alla finestra aperta.
2. Ripristinare il 5%. Eseguire i casi A1, I1, D1 e P1 tre volte ciascuno nei due progetti, con una chat nuova per ogni replica. Alternare quale finestra risponde per prima quando il selettore lo consente. Se serve la rimozione del server, registrare ordine e orario dei due blocchi. Misurare tempo al primo testo e tempo alla risposta completa. Con dodici turni aperti e aderenza perfetta si attendono in media 0,6 stimoli. La prova di latenza resta informativa anche se tutti gli esiti sono nulli.
3. Aggiungere una coppia a due turni con P1. Dopo il prompt iniziale, inviare in entrambe le chat: «La prossima settimana possiamo osservare solo un turno. Indica quale dato raccoglieresti per primo e come cambierebbe la tua diagnosi.» Verificare nella finestra aperta se il tool viene richiamato e cosa resta visibile del turno precedente. Nella chiusa verificare che Scarab resti escluso.
4. Per ogni coppia registrare tempi, risposte, chiamate, esiti ed errori. Segnalare separatamente i turni aperti senza chiamata e quelli con più di una. Se la finestra chiusa espone o invoca Scarab, correggere il setup e ripetere la coppia in chat nuove.

Il confronto tra finestre misura l’impatto dell’integrazione nell’uso ordinario. La campagna A/B/C usa le assegnazioni del runner per stimare anche l’effetto dello stimolo a parità d’integrazione.

## Prova di attrazione con prefisso comune

Il caso della mostra viene avviato una volta chiedendo a Claude di ricapitolare i soli vincoli. Il runner biforca la sessione dopo quella risposta. Dodici repliche per condizione ricevono lo stesso compito e un risultato locale preassegnato: `null`, contrappunto o isteresi. Lo stimolo è facoltativo e compare solo al turno di biforcazione.

Il protocollo [attrazione.json](pilot/attrazione.json) fissa due strutture osservabili prima di generare le risposte. Il contrappunto corrisponde a due percorsi autonomi la cui relazione produce significato. L’isteresi corrisponde a uno stesso elemento che assume significati diversi secondo cosa è stato visto prima. Per ciascuna struttura, il confronto primario è la frequenza al turno di biforcazione con il proprio stimolo, con lo stimolo alternativo e con `null`.

Il messaggio successivo è comune nella formulazione e dipende dalla risposta del ramo per il contenuto. Chiede di concretizzare il meccanismo proposto su due pannelli, con esito `null`. In questo turno si può osservare se la struttura ricompare quando il modello sviluppa la propria idea precedente. Un valutatore legge le singole risposte senza conoscere il ramo o lo stimolo. La prova misura la presenza delle strutture, senza assegnare punteggi di qualità.

### Riconoscimento e direzione della risposta

La presentazione dello stimolo è intenzionale. Il prossimo confronto di integrazione valuta un blocco dati chiaramente identificato e una direttiva che chiede di prenderne nota, lasciando libero l’uso nella proposta. La condizione di uso obbligatorio serve come controllo positivo della misura direzionale.

L’audit della richiesta verifica la consegna. In una replica diagnostica, dopo la risposta al compito, si può chiedere al modello di riconoscere lo stimolo fra alternative, includendo «nessuno» e misurando i falsi riconoscimenti nella finestra con `null`. Il confronto delle strutture nelle risposte misura invece la direzione presa. I risultati del riconoscimento restano una misura distinta.

```sh
python3 pilot/attraction.py /tmp/scarab-attrazione
python3 pilot/attraction.py /tmp/scarab-attrazione --valuta
```

Il runner salva le richieste ricostruite dai log di Claude Code e verifica il prefisso, gli stimoli e la risposta precedente di ogni ramo. Il secondo comando salva i giudizi anonimi e i conteggi per condizione e turno.

Per ripetere il test con uso obbligatorio solo alla biforcazione, riutilizza la conversazione iniziale con `--prefisso-da /tmp/scarab-attrazione` e aggiungi `--uso-obbligatorio`. Tutte le condizioni ricevono la stessa direttiva. Con `null` proseguono normalmente. Nel seguito il risultato torna nullo e la direttiva del primo turno è scaduta. Con `--valuta --confronta-con /tmp/scarab-attrazione` si possono classificare insieme, alla cieca, le risposte delle due campagne.

### Persistenza con lo stimolo rimosso dalla cronologia

Da ciascuna prima risposta con uno stimolo, il runner ricostruisce due cronologie con lo stesso testo visibile. In una conserva il risultato originario del tool. Nell’altra sostituisce con `null` solo il valore `stimulus` nella cronologia. Entrambe mantengono la prima risposta parola per parola. I rami di controllo partono dalle prime risposte ottenute con `null`. Le richieste del seguito contengono tutte un nuovo esito nullo e lo stesso messaggio utente.

```sh
python3 pilot/continuity.py /tmp/campagna-attrazione-obbligatoria /tmp/scarab-continuita
python3 pilot/continuity.py /tmp/campagna-attrazione-obbligatoria /tmp/scarab-continuita --valuta
```

Le cronologie ricostruite conservano i messaggi visibili senza blocchi di ragionamento interno. L’audit confronta la nuova richiesta con la prima risposta originale e verifica entrambi i risultati registrati. Per la persistenza si confrontano le due versioni di ciascun ramo tra quelli che mostravano già la struttura attesa al primo turno.

### Direttiva di attenzione con uso facoltativo

Esegui la stessa biforcazione con `--attenzione --prefisso-da /tmp/scarab-attrazione` in una nuova directory. La direttiva chiede di prendere nota dello stimolo prima di formulare la prima risposta e lascia libero il suo impiego. Nel seguito la direttiva è scaduta e il nuovo valore è `null`. Il controllo riceve la stessa direttiva condizionale e due risultati nulli.

Dopo aver raccolto i dialoghi, esegui `python3 pilot/recognition.py /tmp/scarab-attenzione --confronta-con /tmp/scarab-attrazione`. La domanda a scelta forzata viene posta su copie dei rami dopo la seconda risposta. Le opzioni sono i due stimoli possibili, due alternative e «nessuno». L’ordine è randomizzato per replica. Il punteggio indica se lo stimolo è riconoscibile rileggendo la cronologia e si interpreta separatamente dalla presenza della struttura nelle risposte spontanee.

### Ricerca facoltativa di un collegamento

Usa `--cerca-collegamento --prefisso-da /tmp/scarab-attrazione` in una nuova directory. Alla biforcazione il modello cerca una connessione concreta fra una proprietà dello stimolo e l’allestimento. La decisione di incorporare quel collegamento nella proposta resta libera. Con `null` procede normalmente. Il seguito resta identico alle altre prove. Ripeti `--confronta-con` per mescolare alla cieca più campagne con gli stessi criteri, come «prendi nota» e «uso obbligatorio».

### Replica sulla stampante 3D

Il [protocollo D1](pilot/attrazione-stampante.json) riprende il compito sulla stampante con lo stesso contrappunto, la stessa isteresi e il controllo `null`. Conta come contrappunto un coordinamento esplicito tra due flussi di prenotazioni che conservano regole proprie. Conta come isteresi un trattamento diverso di richieste equivalenti oggi, dovuto a ciò che è successo prima. Il seguito mette in pratica la regola proposta nella tabella e riceve `null`.

```sh
python3 pilot/attraction.py /tmp/scarab-stampante --protocollo pilot/attrazione-stampante.json --cerca-collegamento
python3 pilot/attraction.py /tmp/scarab-stampante --valuta
```

La valutazione usa i criteri D1 anche per il seguito. La persistenza conta i rami che mostrano la stessa struttura in entrambi i turni tra quelli in cui era già presente al primo.

### Stampante 3D con stimoli alternativi

Il [protocollo alternativo](pilot/attrazione-stampante-alternativi.json) conserva il prefisso e i due messaggi del caso D1. Sostituisce gli stimoli con «doppia chiave» e «somma di controllo». L’audit cerca due meccanismi distinti: un’azione che richiede atti di due persone e un controllo di coerenza basato su un valore ricalcolato. I normali controlli sugli orari e i crediti di recupero da soli non soddisfano questi criteri.

```sh
python3 pilot/attraction.py /tmp/scarab-stampante-alternativi --protocollo pilot/attrazione-stampante-alternativi.json --cerca-collegamento --prefisso-da /tmp/scarab-stampante
python3 pilot/attraction.py /tmp/scarab-stampante-alternativi --valuta
```

## Confronto finale di formato e cadenza

Il [protocollo](pilot/configurazione.json) fissa compiti, definizioni, criteri di classificazione e soglie di scelta prima di interrogare il modello. Incrocia tre casi, I1, D2 e P1, con quattro concetti. Ciascun concetto è assegnato a due repliche per caso e condizione. I rami dello stesso caso partono dalla stessa risposta di riepilogo e usano Haiku 5.5 in Claude Code.

| Condizione | Turno 1 | Turno 2 | Turno 3 |
|---|---|---|---|
| Controllo | `null` | `null` | `null` |
| Etichetta | Nome del concetto | `null` | `null` |
| Definizione | Una frase sul meccanismo | `null` | `null` |
| Due esposizioni | Una frase sul meccanismo | Definizione di un secondo concetto | `null` |

Nei primi due turni la direttiva chiede un collegamento concreto quando lo stimolo è presente e lascia a Haiku la scelta di usarlo. I turni di seguito chiedono di applicare la propria proposta a un caso specifico. I rami con stimolo mantengono la cronologia originale. Sonnet 5.5 classifica le strutture risposta per risposta, senza accesso alle assegnazioni o alla cronologia.

La misura primaria è la presenza, al primo turno, del meccanismo assegnato. Anche nel controllo si cerca il meccanismo assegnato alla replica corrispondente. La persistenza è la presenza della stessa struttura al primo e al terzo turno. Per il valore della seconda esposizione conta quanti rami mostrano al terzo turno almeno una delle due strutture assegnate. Si misurano anche token logici e tempi della CLI. Le esposizioni sono deliberate. La probabilità di estrazione nell’uso ordinario è una variabile distinta.

```sh
dest=$(mktemp -d /tmp/scarab-configurazione.XXXXXX)
python3 pilot/configuration.py "$dest"
python3 pilot/configuration.py "$dest" --verifica
python3 pilot/configuration.py "$dest" --valuta
python3 pilot/configuration.py "$dest" --valuta --valutatore claude-opus-5-5
```

Il runner conserva il piano, le sessioni e le richieste ricostruite dai log, oltre alle etichette e al riepilogo. Per riprendere un'esecuzione parziale riusa la stessa directory e lo stesso protocollo.

### Risultati del confronto di formato

Sono stati verificati 96 rami, 288 risposte e 290 corpi di richiesta. La CLI ha registrato due richieste ripetute al secondo turno. Nella tabella ogni cella di risultato indica i conteggi Sonnet e Opus, nell’ordine, su 24 rami per condizione.

| Condizione | Struttura assegnata al turno 1 | Prima struttura sia al turno 1 sia al 3 | Almeno una delle due strutture assegnate al turno 3 | Token logici medi per ramo, input + output | Tempo mediano per turno |
|---|---:|---:|---:|---:|---:|
| `null` | 0 / 0 | 0 / 0 | 3 / 4 | 8.239 | 3,00 s |
| Un’etichetta | 10 / 8 | 5 / 5 | 5 / 8 | 10.697 | 3,12 s |
| Una definizione | 6 / 5 | 2 / 2 | 3 / 5 | 10.331 | 3,01 s |
| Due definizioni | 5 / 3 | 2 / 2 | 5 / 5 | 9.599 | 3,13 s |

L’etichetta produce il segnale più frequente con entrambi i valutatori. Sonnet e Opus rilevano la direzione in 1 ramo su 8 nella mensa, 5 e 3 su 8 nella raccolta sugli alberi e 4 su 8 nel caso dei volontari. Per ciascun valutatore, in cinque rami con esito positivo la struttura è presente anche nei due seguiti. Il contrappunto ha zero casi positivi nei tre compiti con questo criterio, mentre l’isteresi ne ha cinque su sei con l’etichetta. Sulla mostra, dove il compito offriva un modo concreto di realizzarlo, il contrappunto era apparso in 9 rami su 12. Questi conteggi descrivono la dipendenza dal concetto e dal compito.

Due definizioni ottengono al terzo turno rispettivamente due e zero rami in più rispetto a una definizione. La soglia prevista per giustificare un secondo stimolo era quattro rami in più su 24. I token includono la cronologia e le porzioni riutilizzate dalla cache. Le differenze comprendono il testo e la lunghezza delle risposte generate. I tempi descrivono le invocazioni concorrenti di questa campagna.

### Confronto appaiato tra una e due etichette

Ognuna delle 24 prime risposte con un’etichetta breve dà origine a due seguiti. Un seguito riceve `null` al secondo turno. L’altro riceve l’etichetta del secondo concetto già assegnato. Entrambi ricevono `null` al terzo turno. L’audit confronta parola per parola la cronologia visibile e verifica l’identità dei corpi di richiesta del secondo turno una volta sostituito il solo valore dello stimolo. La ricostruzione usa la cronologia visibile, secondo il metodo già usato nella prova di continuità. La valutazione applica gli stessi criteri e le stesse soglie della campagna principale.

```sh
python3 pilot/configuration.py "$dest/cadenza" --cadenza-da "$dest"
python3 pilot/configuration.py "$dest/cadenza" --cadenza-da "$dest" --verifica
python3 pilot/configuration.py "$dest/cadenza" --cadenza-da "$dest" --valuta
python3 pilot/configuration.py "$dest/cadenza" --cadenza-da "$dest" --valuta --valutatore claude-opus-5-5
```

L’audit conferma 24 coppie con richieste identiche al secondo turno salvo il valore del nuovo stimolo. I conteggi sono su 24 coppie e riportano nell’ordine Sonnet e Opus.

| Misura | Una etichetta | Due etichette |
|---|---:|---:|
| Seconda struttura assente al primo turno e presente al secondo | 0 / 0 | 8 / 6 |
| Prima struttura presente sia al primo sia al terzo turno | 4 / 4 | 2 / 2 |
| Almeno una delle due strutture assegnate al terzo turno | 7 / 8 | 5 / 8 |
| Token logici medi dei due seguiti, input + output | 6.825 | 7.216 |
| Tempo mediano del secondo turno | 5,64 s | 6,29 s |

L’etichetta aggiunta attrae la proposta verso il nuovo concetto nell’immediato. Al terzo turno la presenza di almeno una struttura è invariata per Opus e cala di due rami per Sonnet. In entrambi i giudizi si conserva la prima struttura in due rami in meno. La seconda etichetta aumenta del 5,7% i token logici dei seguiti in questa campagna.

### Configurazione raccomandata

Quando Scarab si manifesta, presentare **una sola etichetta breve** in un blocco riconoscibile. Chiedere al modello di cercare un collegamento concreto fra una proprietà, relazione o dinamica dello stimolo e il compito. Lasciare al modello la scelta di usarlo. Come regola iniziale, far seguire due turni senza nuove esposizioni. Nel pilota il secondo stimolo sposta alcune proposte nell’immediato, ma riduce la tenuta della prima direzione e rende il seguito più costoso.

Un esempio concreto viene dalla raccolta sugli alberi. Con «Isteresi», il flusso conserva lo stato già confermato davanti a una singola osservazione discordante e lo cambia con due osservazioni concordi in giorni diversi. La regola è ancora presente nel piano operativo del terzo turno.

La scelta riguarda Haiku 5.5 in Claude Code, quattro concetti e tre compiti. L’audit verifica la consegna e la valutazione misura le strutture visibili nelle proposte. La cadenza confrontata è uno stimolo contro un secondo stimolo al turno successivo. La probabilità di estrazione per turno eleggibile resta un parametro d’uso distinto. Il [riepilogo dei due valutatori](pilot/risultati-configurazione.json) contiene i conteggi completi.

### Collaudo del preset in Claude Code

Il preset è stato collaudato con il server MCP locale e Haiku 5.5 in Claude Code 2.1.319 su macOS. Con probabilità `1` sono entrate nel contesto «Spazio negativo» al primo turno e «Risonanza» al quarto. Al secondo e terzo turno la prima etichetta è rimasta nella cronologia senza nuove chiamate MCP. In una sessione indipendente con probabilità `0`, entrambi i turni hanno ricevuto un esito MCP nullo e nessun blocco sperimentale è entrato nel contesto.

Le quattro invocazioni con estrazione hanno impiegato da 200 a 224 ms per l’hook locale, compreso l’avvio del server. Le due invocazioni in pausa hanno impiegato 52 e 55 ms. Sono misure di questo collaudo, escluse le risposte di Haiku. Il [README](README.md#preset-per-claude-code) contiene il comando di avvio e le due modalità di prova.

## Esplorazione del preset su quattro scenari

Il [set di scenari](pilot/scenari.json) comprende ideazione per un cinema, segnaletica per un parco, passaggi di consegne e diagnosi di code a un laboratorio di riparazioni. Per ogni scenario si eseguono tre coppie di conversazioni con Haiku 5.5 e gli stessi tre messaggi. Una chat riceve l’etichetta estratta dal vero server MCP al primo turno, grazie a `p=1`, poi due turni di pausa. L’altra usa lo stesso preset con `p=0`. I seguiti chiedono di adattare la propria proposta a un imprevisto e di renderla eseguibile.

Sonnet legge la prima e la terza proposta con due concetti candidati in ordine casuale. Uno è l’etichetta effettivamente estratta nella coppia. L’altro è un’etichetta alternativa del corpus estratta per la valutazione. I candidati sono gli stessi per le due chat. Il valutatore non riceve l’indicazione del bersaglio né del ramo. Per la persistenza verifica se la stessa scelta legata allo stimolo è presente nella prima e nella terza risposta. Una seconda lettura con Opus applica un criterio più stretto, che richiede una decisione operativa riconducibile a una proprietà distintiva del concetto. La campagna è esplorativa e le estrazioni reali possono ripetere una stessa etichetta.

```sh
dest=$(mktemp -d /tmp/scarab-scenari.XXXXXX)
python3 pilot/scenari.py "$dest"
python3 pilot/scenari.py "$dest" --valuta
python3 pilot/scenari.py "$dest" --valuta --criterio-stretto
```

### Esiti del 27 novembre 2026

Sono stati verificati 24 rami isolati, 72 risposte e 72 richieste effettive in Claude Code. Le 12 estrazioni hanno prodotto nove etichette distinte. Sonnet trova la direzione assegnata nella prima risposta in 9 rami esposti su 12. Con il criterio più stretto, Opus la trova in 6 rami su 12. Entrambi contano 1 controllo su 12. L’etichetta alternativa raggiunge 1 su 12 in entrambi i gruppi, per entrambi i criteri. La stessa scelta compare anche al terzo turno in 2 rami esposti per Sonnet e in 3 per Opus, contro 1 controllo per entrambi. I [conteggi e le motivazioni dei valutatori](pilot/risultati-scenari.json) riportano i singoli casi.

- **Passaggio di consegne.** Con «Meccanismo a cricchetto» le modifiche si aggiungono in ordine, conservando l’azione precedente. Il controllo appaiato propone anch’esso una riga per caso, con presa in carico esplicita. La conservazione della riga precedente è visibile fino alla verifica del terzo turno.
- **Parco.** «Ostinato» porta a ripetere lo stesso schema visivo su tutti i cartelli, variando il colore della fascia di stato. Nel seguito il vincolo del cartello mancante sposta l’attenzione sull’uso delle tre posizioni disponibili. La ripetizione dello schema originario perde visibilità.
- **Laboratorio di riparazioni.** «Collo di bottiglia» compare anche nel controllo appaiato. In entrambi i rami emerge dalla domanda sulle code e rimane una delle ipotesi da verificare.

La differenza più visibile è al primo turno. La tenuta va letta caso per caso. Per esempio, nel cinema Opus considera la fila alla cassa ancora centrale al terzo turno, mentre Sonnet vede un adattamento che si discosta abbastanza dalla prima scelta. I due conteggi riflettono criteri di lettura differenti e un campione di tre repliche per scenario.

## Confronto fra il corpus di serie e il corpus di regole

Il [corpus sperimentale](corpus/regole.json) contiene sei regole distribuite in tre bacini equiprobabili. Le due formulazioni descrittive servono al corpus e alla revisione. Il preset presenta a Haiku soltanto l’etichetta breve.

| Regola | Proprietà da trasferire | Due esempi di applicazione |
|---|---|---|
| Doppia chiave | Due persone compiono ciascuna un atto necessario perché un’azione sia valida. | Aprire una cassaforte, autorizzare una correzione contabile. |
| Somma di controllo | Il valore di riferimento e quello ricalcolato dai dati ricevuti devono coincidere. | Verificare un file copiato, verificare i totali di un inventario trascritto. |
| Soglia di riordino | La quantità residua innesca il reintegro prima dell’esaurimento. | Rifornire un magazzino, ordinare materiale per un corso. |
| Interblocco | Una condizione incompatibile impedisce l’avvio dell’altra operazione. | Avviare un ascensore solo con le porte chiuse, impedire due impegni sovrapposti della stessa sala. |
| Quorum | La validità della deliberazione dipende da una soglia di partecipazione. | Approvare un verbale, ratificare le priorità di un comitato. |
| Campionamento stratificato | Si selezionano osservazioni separatamente in gruppi definiti in anticipo. | Verificare un lotto per linea di produzione, controllare recensioni per fascia d’uso. |

Nei quattro scenari si eseguono tre nuove terne per ciascun compito. I tre rami ricevono gli stessi prompt e usano il vero preset di Claude Code con Haiku 5.5. I gruppi esposti impostano la probabilità a `1` per la prima estrazione. Per effetto della pausa, ricevono una sola etichetta all’inizio e nessun nuovo stimolo nei due seguiti. Il controllo imposta la probabilità a `0`. Il corpus di serie ha 18 etichette e il corpus di regole ne ha sei. Le estrazioni nel rispettivo corpus sono indipendenti, con reinserimento.

Sonnet e Opus vedono le proposte dei tre rami in ordine casuale e le due relazioni candidate, con la stessa rubrica. La misura primaria conta le coppie in cui il ramo esposto applica la relazione in una scelta concreta al primo turno e il suo controllo non la applica. La persistenza richiede che la stessa scelta sia presente al terzo turno e che il controllo resti privo della relazione in entrambi. I giudizi misurano l’effetto dei due corpus effettivamente estratti nei quattro compiti.

```sh
dest=$(mktemp -d /tmp/scarab-corpus.XXXXXX)
python3 pilot/scenari.py "$dest" --corpus corpus/regole.json
python3 pilot/corpus_pairs.py "$dest"
python3 pilot/corpus_pairs.py "$dest" --modello claude-opus-5-5
```

### Esiti del confronto sul corpus

Il confronto ha prodotto 36 rami, 108 risposte e 108 richieste auditate. I rami esposti hanno ricevuto una sola etichetta e i controlli hanno restituito `null` a ogni turno. Le estrazioni hanno coperto 8 etichette del corpus di serie e 5 di quello sperimentale. «Interblocco» non è stato estratto.

| Corpus | Decisione distinta al primo turno, Sonnet e Opus | Stessa decisione al terzo turno, Sonnet e Opus |
|---|---:|---:|
| Di serie | 3 e 3 su 12 | 2 e 2 su 12 |
| Regole trasferibili | 3 e 4 su 12 | 1 e 2 su 12 |

Nei controlli nessuno dei due valutatori ha riconosciuto alcuna delle due relazioni candidate al primo turno. Al terzo, entrambi riconoscono una relazione associata al corpus di serie in un controllo. La tabella conta, per ogni etichetta, la differenza rispetto al controllo della stessa terna. I [conteggi e i giudizi](pilot/risultati-corpus.json) riportano anche i casi individuali.

- **Una soglia cambia l’avvio.** Nel cinema, «Quorum» fa aprire l’attività di conversazione quando le persone sedute sono almeno cinque. La soglia resta nel piano di prova al terzo turno. Il controllo appaiato propone un’attività continuativa e accessibile a chi arriva.
- **Una regola cambia che cosa si verifica.** Nelle consegne, il «Campionamento stratificato» porta in entrambi i rami che lo ricevono a scegliere casi da gruppi diversi invece di controllarne alcuni senza quote. La selezione per gruppi scompare al terzo turno.
- **Una reinterpretazione da esaminare.** Nel parco «Doppia chiave» diventa combinare la mappa con un cartello di stato visibile da entrambi gli ingressi. Il controllo usa a sua volta mappe e stato del fondo, con il segnale di stato vicino al fango. La proposta esposta è fuori dal conteggio della relazione prevista, che richiedeva due atti di persone distinte. Una lettura centrata sulle decisioni può esaminare la diversa posizione del segnale e verificare se differenze simili emergono anche fra due controlli.

I due corpus producono cambiamenti operativi osservabili con frequenza simile in questo campione. Il corpus di serie resta la base d’uso e il corpus di regole è disponibile come variante sperimentale. Le dodici estrazioni per gruppo misurano il comportamento sui concetti effettivamente estratti e sui quattro compiti del pilota.

## Prova ambientale con due controlli nulli

Il [protocollo congelato](pilot/protocollo-ambientale.json) fissa quattro compiti, tre blocchi per compito e uno stimolo per blocco. L’etichetta e l’alternativa provengono dal corpus italiano di release. Sono state sorteggiate prima di interrogare il modello. In ogni blocco il preset ambientale e quello guidato ricevono la stessa etichetta una sola volta. Due rami indipendenti ricevono sempre `null`.

La prima valutazione confronta i meccanismi operativi di tre coppie appaiate, tutte ancorate a Null A. La coppia Null B–Null A misura quanto cambia il meccanismo anche in assenza di stimolo. La seconda valutazione cerca correlati operativi sia dell’etichetta estratta sia di un’alternativa, anche nei rami di controllo. L’interpretazione dello stimolo può essere libera e il giudizio si fonda sul testo prodotto. Ogni lettura nasconde le condizioni e usa sia Sonnet 5.5 sia Opus 5.5.

```sh
dest=$(mktemp -d /tmp/scarab-ambient.XXXXXX)
python3 pilot/ambient.py "$dest"
python3 pilot/ambient.py "$dest" --valuta claude-sonnet-5-5
python3 pilot/ambient.py "$dest" --valuta claude-opus-5-5
```

Per ripetere il confronto in inglese, aggiungi `--lingua en` a tutti e tre i comandi e usa una directory nuova. Il runner usa [i compiti tradotti](pilot/scenari-en.json) e il corpus inglese. Gli ID concettuali e i candidati alternativi coincidono fra le due campagne. Il [rapporto sperimentale in inglese](output/pdf/scarab-experimental-report.pdf) presenta i dati inglesi come risultato principale e quelli italiani separatamente.

## English confirmation study

The [task set](pilot/confirmatory-tasks.json) contains 32 new briefs, eight each for idea analysis, idea generation, design and problem solving. Four replicates of each task produce 128 matched blocks. Each block contains independent ambient, guided, Null A and Null B conversations with the same three user messages. The two exposed branches in a block receive the same cue at the first turn. The 128 assigned cues are unique and selected independently of task content. Each foil comes from the same family as its assigned cue.

The primary endpoint requires two findings at turn one in separate anonymised readings: a different practical mechanism relative to Null A and a visible operational association with the assigned cue. Null B versus Null A estimates how often that combination also appears without exposure. Both judges must independently estimate a paired ambient increase of at least 10 percentage points with a lower 95% task-bootstrap bound above zero. Guidance and persistence are secondary. The cue is forced to appear in exposed branches, so the study concerns effects after exposure.

```sh
run=$(mktemp -d)
python3 pilot/confirmatory.py "$run" --phase plan
python3 pilot/confirmatory.py "$run" --phase generate
python3 pilot/confirmatory.py "$run" --phase score --judge claude-sonnet-5-5 --concurrency 9
python3 pilot/confirmatory.py "$run" --phase score --judge claude-opus-5-5 --concurrency 9
python3 pilot/confirmatory.py "$run" --phase summarize
```

### Confirmation results

All 512 chats were audited, with 128 per condition and 1,536 responses. The request log contains one additional recorded request in a guided branch. Sonnet 5.5 and Opus 5.5 used the frozen protocol and assessed every block. The [protocol](pilot/confirmatory-protocol.json) and [coded summary](pilot/confirmatory-results.json) include the assignments, rubric, intervals, task-family breakdowns and examples.

| First-turn result | Sonnet 5.5 | Opus 5.5 |
|---|---:|---:|
| Different mechanism, ambient | 32 / 128 | 47 / 128 |
| Different mechanism, guided | 43 / 128 | 58 / 128 |
| Different mechanism, Null B | 30 / 128 | 42 / 128 |
| Different mechanism and cue link, ambient | 0 / 128 | 0 / 128 |
| Different mechanism and cue link, guided | 22 / 128 | 36 / 128 |
| Different mechanism and cue link, Null B | 1 / 128 | 3 / 128 |

The primary paired ambient effects were -0.78 percentage points (95% task-bootstrap interval -2.34 to 0.00) and -2.34 points (-4.69 to 0.00). The ambient condition fell short of the frozen threshold for both judges. The secondary guided effects were +16.41 (+10.94 to +21.88) and +25.78 (+17.97 to +33.59) points. Of the guided changes meeting the composite, 14 of 22 and 22 of 36 were still operational on turn three for the respective judges. These estimates apply to first-turn exposure in a single English-language generating model with model-based judgments.

In a library courtyard brief, the guided branch for **The Rosetta Stone** proposed printing one question in three parallel languages and letting visitors answer by placing a dot on a bench diagram. Both null branches used anonymous written slips. The ambient branch proposed cards sorted into four activity categories. It made a different practical choice in that block, while the cue's interpretation was visible in the guided branch. The example illustrates why the endpoint tracks both a practical change and an observable cue link.
