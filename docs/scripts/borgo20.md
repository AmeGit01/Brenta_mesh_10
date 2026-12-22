# borgo20.py

Undicesimo passo (2026-12-14). Rifà le sezioni di Borgo con un passo di **20 ± 0.2 m** fra la B16150 e la B16750, al posto dei 50 m. A Borgo il numero di Froude cambia spesso e il modello 1D, con sezioni ogni 50 m, non riproduce il 2D.

* **Sezioni che restano uguali:** B16150, **B16550** (contiene la nodestring `idrometro_Borgo`) e B16750. Geometria, centerpoint e bankpoint non cambiano.
* **Posizioni nuove:** intervalli uguali lungo la linea d'asse B:
  * da B16150 a B16550: 20 intervalli di 402.915 / 20 = **20.146 m**;
  * da B16550 a B16750: 10 intervalli di 201.812 / 10 = **20.181 m**.
* **Nomi:** B16170, B16190, … (16150 + 20 k), fino alla B16730.
* **Stazioni saltate:**
  * dentro la zona `keep_clear` della configurazione (Ponte Bordignon, da 5 m a monte a 20 m a valle);
  * oppure la cui sezione attraverserebbe una faccia con `buco` = 1 (pile dell'edificio delle paratoie, impalcato del ponte).
* **Centro e direzione:** come nella skill. Il centro è sulla linea d'asse B; la direzione è perpendicolare alla corda tra s − 1 e s + 1 m.
* **Estremi:** seguono la regola delle sezioni di Borgo disegnate a mano. Per ogni lato, procedendo dal centro verso l'esterno, la sezione finisce:
  1. sulla prima nodestring che non è una sezione (`edificio_*`, la facciata di un edificio);
  2. oppure dove esce dalla prima striscia di muro attraversata (faccia di classe `wall`, cioè regione `muro`); le pile (buchi) si attraversano.

  In entrambi i casi il bankpoint ha `tipo` = `regola` = `muro`. `verify3` chiede che un bankpoint `nodestring` sia un vertice della nodestring, mentre questi cadono a metà della facciata.
  3. Altrimenti, cioè senza muri né edifici entro 20 m, la sezione finisce alla distanza dal centro interpolata linearmente in s tra le sezioni disegnate a mano: `tipo` = `regola` = `manuale`.

  Il 14 dicembre 2026 i bankpoint scritti con le regole provvisorie (`bl<fid>`, nome dell'edificio, `interp_borgo20`) sono stati riportati a queste convenzioni: backup `20261214l`.

## Requisiti

* Interprete: `python3` di Anaconda (`~/anaconda3/bin/python3`).
* Importa `common.py` e `geom.py` da `skills/river-cross-sections/scripts/`.

## Input

* Argomento 2: la cartella dei layer del progetto (`layers`). La legge soltanto.
* Argomento 3: una cartella di lavoro della skill (WD), con `rcs_config.json`, `layers/` e `work/`.
* Layer usati: `boundary_50m`, `breaklines_50m`, `regioni_ponti_50m`, `centerpoints_50m`, `bankpoints_50m`, `centerline_50m`.
* Configurazione: `params.placement` (`tangent_half`, `keep_clear`), `face_classes`, `bankpoint_values`, `sections`.

## Sottocomandi

| Comando | Cosa fa | Produce |
|---|---|---|
| `prep` | Grafo planare dei layer derivati **senza sezioni** (stesso formato di `graph.py`), stazioni, estremi delle sezioni nuove. | `work/graph.pkl`, `work/borgo_ends.json`; stampa le stazioni saltate e gli estremi |
| `assemble` | Payload per `write3.py` con tutte le sezioni in ordine (il tratto B16150–B16750 riscritto in ordine di progressiva), linee d'asse, centerpoint e bankpoint. I bankpoint nuovi hanno z nulla: `write3` legge la cella del DTM. | `work/borgo_payload.json`, `work/secs_new.json`, `work/near_nodes.json` |
| `insert` | Dopo un `prep only=...`: inserisce le stazioni di `work/borgo_ends.json` fra le sezioni **attuali**, che restano come sono, comprese quelle aggiunte a mano senza centerpoint. Ogni ramo è ordinato per progressiva. Per una sezione senza centerpoint: centro = incrocio con la sua linea d'asse; estremi `manuale`, oppure `nodestring` se cadono su una nodestring; z nulla. | `work/borgo_payload.json`, `work/secs_new.json`, `work/near_nodes.json` |
| `regions` | Dopo `regions2.py` della skill: aggiunge al payload solo i punti da togliere o da aggiungere nelle facce toccate dalle sezioni nuove o tolte. Gli altri suggerimenti vengono elencati e lasciati stare. | `work/borgo_payload.json` aggiornato |

## Opzioni di `prep` e `regions`

* `only=N1,N2`: calcola solo queste stazioni.
* `allow_hole=N`: tiene la stazione anche se attraversa un buco.
* `allow_clear=N`: ignora `keep_clear` per la stazione, che però non deve attraversare un buco.
* `changed=N1,...` (per `regions`): sezioni modificate a mano, le cui facce vanno considerate.

Nella ricerca degli estremi i buchi (pile) vengono attraversati e non contano come muro.

## Uso

```
WD=<cartella di lavoro della skill>
~/anaconda3/bin/python3 scripts/borgo20.py prep layers $WD
~/anaconda3/bin/python3 scripts/borgo20.py assemble layers $WD
(cd $WD && ~/anaconda3/bin/python3 <skill>/scripts/regions2.py)
~/anaconda3/bin/python3 scripts/borgo20.py regions layers $WD
(cd $WD && /usr/bin/python3 <skill>/scripts/write3.py work/borgo_payload.json <tag>)
```

Poi `snap_near_nodes.py` e le verifiche consuete.

## Risultato del 14 dicembre 2026

* 25 sezioni nuove al posto di 10 sezioni da 50 m (B16200, B16250, …, B16700, esclusa la B16550).
* Stazioni saltate:
  * B16230 (s 16333.36), 0.9 m a valle dell'impalcato del Ponte Bordignon, dentro la zona `keep_clear`;
  * B16450 e B16470 (s 16554.96 e 16575.11), che attraverserebbero le pile dell'edificio delle paratoie (s 16552–16589).
* Estremi: 23 su un muro, 11 su una nodestring di edificio, 16 interpolati.

## Seconda parte del 14 dicembre 2026 (richiesta dell'utente)

* Aggiunte con `prep only=B16230,B16470 allow_clear=B16230 allow_hole=B16470` e `insert`:
  * **B16230:** a sinistra fino al muro 1463 (7.94 m), a destra fino al muro 1462 (8.59 m). Passa a 0.50 m da `Ponte_Bordignon_valle`.
  * **B16470:** a sinistra fino al muro 1070 (10.00 m), a destra fino a `edificio_paratoie_borgo` (14.54 m). Attraversa le due pile.
* La B16450, disegnata a mano dall'utente, è stata tenuta così com'è.
