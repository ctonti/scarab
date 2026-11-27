# Scarab corpus

The release corpus contains **216 concepts in 18 families**, with 12 concepts in each family. The [Italian catalogue](it.json) and [English catalogue](en.json) share family identifiers, concept IDs, and ordering. Each entry has a short label, one sentence of context, and a longer form. The Claude Code preset exposes only the short label.

| Family | Scope | Example |
|---|---|---|
| People | People and characteristic practices | Maria Sibylla Merian |
| Quotations | Traditional sayings and short literary fragments | The rest is silence |
| Habits of thought | Ways of looking at a question | Problem inversion |
| Disciplines | Fields with different units of observation | Cartography |
| Natural patterns | Forms and behaviour found in nature | Seed dispersal |
| Physical patterns | Dynamics and transitions | Hysteresis |
| Mathematical structures | Relationships and formal patterns | Invariant |
| Paradoxes | Apparent contradictions and reversals | Simpson's paradox |
| Anomalies | Surprising observations and counterintuitive effects | Mercury's perihelion |
| Historical events | Episodes, discoveries and transformations | The first ARPANET message |
| Art | Composition, materials and techniques | Negative space |
| Music | Relationships between sounds and events | Counterpoint |
| Cultures | Practices, rituals and shared habits | Ritual hospitality |
| Language | Forms, meanings and shifts in usage | False friend |
| Open questions | Questions still debated or unresolved | P versus NP |
| Everyday life | Familiar objects and situations | A drawer of keys |
| Technologies | Inventions and mechanisms | Ratchet mechanism |
| Narratives | Original fictional scenes | The half-open bridge |

Family design follows the project brief. The collection spans cues with explicit relationships as well as ordinary or ambiguous material. Descriptions illustrate the cue. The files contain no expected model answer or mapping from a question to a stimulus. The server samples a family and then a concept uniformly within the selected language. Selection allows repeated draws.

## Editorial notes

- The longer and shorter descriptions were written for Scarab. The narratives are fictional. The quotation family uses short historical fragments and traditional sayings, with localised labels. Named references include Terence, *Heauton Timorumenos* line 77, Dante, *Inferno* I.1, and the Hippocratic *Aphorisms* I.1. [Shakespeare, *Hamlet* V.2](https://www.folger.edu/explore/shakespeares-works/hamlet/read/5/2/) · [John Donne, *Devotions*, Meditation XVII](https://www.gutenberg.org/cache/epub/23772/pg23772-images.html)
- Examples of references for factual entries include the first ARPANET message, Apollo 8's *Earthrise*, and the statements of P versus NP and the Riemann hypothesis. [Computer History Museum](https://computerhistory.org/press-releases/museum-celebrates-arpanet-anniversary/) · [NASA](https://science.nasa.gov/resource/image-earthrise/) · [Clay Mathematics Institute, P versus NP](https://www.claymath.org/millennium/p-vs-np/) · [Clay Mathematics Institute, Riemann hypothesis](https://www.claymath.org/millennium/riemann-hypothesis/)
- The [pilot baseline](../pilot/corpus-baseline.json) and [rules comparison corpus](regole.json) are the smaller, historical Italian selections. Published pilot results concern those samples and their documented prompts.
