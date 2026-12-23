# ponti23.py

Dodicesimo passo (2026-12-23). Mette **una sezione sulla sezione di monte di ogni ponte**, come chiesto dall'utente. Si sposta la sezione più vicina e si cambiano meno sezioni possibile. I nomi restano quelli di prima. La tolleranza sul passo è stata allargata a mezzo passo, 50 ± 25 m e 20 ± 10 m, proprio per permettere questi spostamenti.

* **Ponti P13, P17, P20, P27, Filippini:** la sezione più vicina va sulla nodestring di monte del ponte:

  | Sezione | Nodestring |
  |---|---|
  | B03850 | `P13_monte_idrometro_Ponte_Cervia` |
  | B07050 | `P17_monte` |
  | B09850 | `P20_monte` |
  | B11500 | `P27_monte` |
  | B33150 | `Ponte_Filippini_monte` |

  * **Centro:** incrocio della nodestring con la linea d'asse B.
  * **Direzione:** quella della nodestring.
  * **Larghezza:** quella solita (scelta dell'utente: "sulla linea, larghezza solita"). Piede e testa della sponda si cercano sul grafo planare lungo la nodestring, poi si usano `next_bed.py`, `obst.py` e `bank.py` della skill. Le distanze non superano le estremità della nodestring.
  * Nel grafo usato per i bankpoint mancano le cinque nodestring di monte e le breakline che ci stanno sopra (1421, 1113, 1115, 1117, 1417). Altrimenti farebbero da ostacolo lungo la propria linea: la prima prova dava 3.48 m a destra della B11500.
* **Ponte Bordignon (B16230):** sezione a **4 vertici** (indicazione dell'utente), da sinistra a destra:
  1. lato esterno del muretto sinistro;
  2. lato interno del muretto sinistro;
  3. lato interno del muretto destro;
  4. lato esterno del muretto destro.

  I vertici sono quelli delle breakline dei muretti, presi esattamente. I bankpoint sono `muro`/`muro`.
* **Vertici in comune:** dopo la scrittura, gli estremi di ogni sezione dei ponti diventano vertici della nodestring di monte e della breakline sottostante (sottocomando `vtx`). Le tre linee coincidono esattamente e il grafo non ha più facce di area nulla. La geometria non cambia: la distanza di Hausdorff è < 1e-8 m, ed è verificata.
* **Punti regione:** si tengono solo le proposte di `regions2.py` entro 60 m dalle sezioni spostate (posizione vecchia o nuova). Si scartano:
  * le facce di area nulla, cioè con distanza dai bordi < 1 cm;
  * la rimozione degli originali 61 e 62 delle pile.

  Si tolgono invece i punti pila 1117 e 1119 (`DROP_EXTRA`), doppioni rimasti da quando la B16470 non taglia più le pile.

## Requisiti

* Interprete: `python3` di Anaconda (`~/anaconda3/bin/python3`).
* Importa `common.py` e `geom.py` da `skills/river-cross-sections/scripts/`.

## Uso

```
WD  = cartella di lavoro della skill (rcs_config.json, layers -> layers del progetto, work/)
WDP = cartella di lavoro per i bankpoint: layers/ con collegamenti ai layer del progetto più boundary_nomonte.gpkg
      (boundary senza le cinque nodestring di monte); rcs_config.json con questi ingressi

~/anaconda3/bin/python3 scripts/ponti23.py prep layers WDP        # WDP/work/graph.pkl, sec_in.json
(in WDP) next_bed.py, obst.py, /usr/bin/python3 bank.py           # skill: WDP/work/bank_out.json
~/anaconda3/bin/python3 scripts/ponti23.py assemble layers WD WDP # WD/work/ponti_payload.json, secs_new.json, near_nodes.json
(in WD) regions2.py                                               # skill: WD/work/regions2.json
~/anaconda3/bin/python3 scripts/ponti23.py regions layers WD      # aggiunge reg_drop / reg_new al payload
(in WD) /usr/bin/python3 write3.py work/ponti_payload.json <tag>
~/anaconda3/bin/python3 scripts/ponti23.py vtx layers WD          # WD/work/ponti_vtx.json (bl, bd)
(in WD) /usr/bin/python3 write3.py work/ponti_vtx.json <tag>
```

Poi si fa il giro di verifiche della skill.

## Input

* I layer del progetto, che lo script legge soltanto: `boundary_50m`, `breaklines_50m`, `centerline_50m`, `centerpoints_50m`, `bankpoints_50m`, `regioni_ponti_50m`.
* La configurazione `rcs_config.json` della cartella di lavoro, per `extra_lines` e le zone di passo.

## Output

Solo file in `WD/work` e `WDP/work`; i layer li scrive `write3.py`:

* `ponti_payload.json`: geometria nuova delle 6 sezioni, centerline, centerpoint e bankpoint ricostruiti, punti regione;
* `ponti_vtx.json`: 5 breakline e 5 nodestring con i vertici in più.

Lo script stampa larghezze, regole dei bankpoint e passo con le sezioni vicine.

## Esito del 23 dicembre 2026

| Sezione | sx (m, regola) | dx (m, regola) | Larghezza prima → dopo (m) | Passo monte / valle (m) |
|---|---|---|---|---|
| B03850 | 7.42 max/mid | 7.23 max/mid | 18.7 → 14.6 | 61.84 / 38.41 |
| B07050 | 8.45 max/mid | 8.54 max/mid | 19.8 → 17.0 | 56.23 / 43.77 |
| B09850 | 8.02 max/mid | 7.92 max/mid | 20.7 → 15.9 | 40.11 / 60.39 |
| B11500 | 7.88 max/mid | 9.19 max/mid | 29.8 → 17.1 | 40.05 / 60.45 |
| B33150 | 24.01 max/toe15 | 17.60 fallback/mid | 44.7 → 41.6 | 29.92 / 71.08 |
| B16230 | 8.15 muro | 8.54 muro | 16.5 → 16.7 | 12.30 / 27.99 |

Il Ponte Zaccon non ha una nodestring di ponte, solo l'idrometro, quindi non ha una sezione propria. La B16150, inizio della zona a 20 m, non è cambiata, e la zona B16150–B16750 è rimasta la stessa.

Backup:
* `20261223`: stato di partenza;
* `20261223a`: prima delle sezioni;
* `20261223b`: prima dei vertici in comune.
