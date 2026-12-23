# Registro del lavoro

Questo registro racconta in ordine cronologico cosa è stato fatto sui dati del Brenta, con le decisioni prese, i numeri ottenuti e le verifiche eseguite. Le regole generali e il perché delle scelte sono spiegati in [Brenta_regole_e_metodo.md](Brenta_regole_e_metodo.md). Gli script usati sono in `scripts/` e sono descritti in [scripts/README.md](scripts/README.md).

La richiesta di partenza era replicare il lavoro descritto nei documenti di `docs/` con sezioni ogni 50 m ± 0.5 m, usando i dati di `layers/`.

## 9 novembre 2026

### Lettura dei documenti e inventario dei dati

Ho letto i quattro documenti di partenza: le note di passaggio di consegne, il report sulla suddivisione delle nodestring, quello sui bankpoint e quello sulle sezioni a 50 m. Questi documenti sono stati poi riassunti in `Brenta_regole_e_metodo.md` ed eliminati.

Poi ho fatto l'inventario di `layers/`, leggendo solo metadati e attributi. La prima sorpresa è stata che **i dati non corrispondevano a quelli descritti nei report**. I report parlavano di un tratto di prova di circa 6 km, mentre in `layers/` c'era l'intero modello:

| | Nei report (tratto di prova) | In `layers/` |
|---|---|---|
| Estensione | circa 6 km, E 679780–684663 | circa 30 km, E 675836–705405 |
| `boundary.gpkg` | 34 feature, comprese le sezioni `S****` | 53 feature (condizioni al contorno, ponti P13, P17, P20, P27, Bordignon, Filippini, edifici di Borgo, divergenza, boale…) e nessuna sezione |
| `regioni_ponti.gpkg` | 44 punti | 176 punti, con 29 combinazioni di nome, materiale e area massima |
| `breaklines.gpkg` | cigli già allargati a 40 m | 1285 feature, stato da verificare |
| Linea d'asse, punti d'asse, bankpoint | presenti | assenti |
| DTM | ritaglio `DTM_finale_clip.tif` | solo il DTM completo `DTM_finale.tif` (0.25 m, nodata −9999) |

In più c'erano `quote_fisse.gpkg`, `punti_quote_fisse.gpkg` e `quote_fisse_elevation-mesh.2dm`, che non riguardano questa fase. Sul computer erano disponibili GDAL da riga di comando, il Python di sistema con GDAL e PyQGIS e il Python di Anaconda con geopandas, shapely 2.1.2 e numpy.

### Analisi del dominio

Per non interferire con QGIS ho lavorato su copie di `boundary`, `breaklines` e `regioni_ponti` in una cartella temporanea.

Il grafo planare formato da breakline e nodestring ha **173 facce**. Nessuna è senza punto regione, ma una ne contiene due (fid 57 e 58), e due punti (fid 65 e 135) non cadono in nessuna faccia perché hanno geometria nulla. In `breaklines` ci sono 14 righe con geometria vuota o nulla.

Dallo scheletro del poligono d'alveo ho misurato un'asta principale di circa 34.1 km, da `BC_caldonazzo` a `BC_brenta_valle`, pari a circa 682 sezioni a 50 m. A questa si aggiungono 17 rami laterali, per 9.1 km in tutto. Lungo l'asta la larghezza del corridoio (letto più sponde) cambia molto:

| Tratto | Progressiva (km) | Corridoio: 5° perc. / mediana / 95° perc. (m) | Letto, mediana (m) | Quota sotto 40 m |
|---|---|---|---|---|
| Caldonazzo – P13 | 0 – 3.9 | 25.9 / 30.6 / 52.5 | 5.2 | 78 % |
| Tratto di prova dei report | 4.2 – 10.2 | 28.2 / 31.7 / 39.2 | 8.1 | 99 % |
| P20 – divergenza | 10.2 – 13.2 | 33.8 / 40.1 / 42.1 | 9.1 | 48 % |
| Borgo (divergenza – confluenza) | 13.2 – 17.3 | 49.8 / 58.4 / 70.8 | 9.4 | 2 % |
| A valle di Borgo | 17.3 – 22.8 | 50.2 / 66.5 / 141.1 | 15.6 | 0 % |
| Valle | 22.8 – 34.1 | 77.9 / 100.4 / 219.4 | 29.3 | 0 % |

Da questi numeri ho tratto quattro conclusioni.

* I dati di `layers/` sono quelli **precedenti all'allargamento** dei cigli. Nel tratto di prova la mediana è 31.7 m, lo stesso valore che i report indicavano prima di allargare.
* Il limite di ricerca dei bankpoint a 15 m dalla mezzeria funziona solo con un corridoio di circa 40 m. Dove il letto supera i 30 m, circa 6.4 km dell'asta, il piede è già oltre i 15 m e la regola non si può applicare così com'è.
* Il corridoio è più stretto di 40 m su circa 10.8 km, quasi tutti a monte di Borgo.
* Serviva una linea d'asse nuova, perché `layers/` non ne conteneva una.

A questo punto non avevo ancora scritto né modificato nulla, e ho chiesto all'utente come procedere.

### Decisioni dell'utente

* Le sezioni si fanno sull'**asta principale e sul Brenta vecchio**.
* L'allargamento dei cigli va scritto in un **file nuovo**, senza toccare `breaklines.gpkg`. Dopo Borgo il fiume si allarga molto, quindi il criterio dei 40 m va adattato.
* Dove il letto supera i 30 m, la ricerca del bankpoint arriva fino a **15 m dal piede di ciascuna sponda**, sempre restando a 5 m dal ciglio.

### Linee d'asse

La linea d'asse dell'**asta principale** segue lo scheletro del poligono d'alveo da `BC_caldonazzo` a `BC_brenta_valle`, preferendo il centro del letto. Dopo la lisciatura è lunga 33 981.6 m.

Il **Brenta vecchio** va dalla `divergenza_valle_brenta_vecchio` alla confluenza, intorno a E 689850, ed è lungo 3 058.7 m. Per tenerlo sul letto principale ho imposto alcuni punti di passaggio; senza, il percorso deviava nella striscia parallela del boale o nel collegamento `boale_sifone`.

La lisciatura usa un filtro gaussiano di ampiezza 6 m dove il letto è stretto, fino a 60 m dove è largo.

Tra E 677880 e 678420 l'alveo si divide in due rami. Ho fatto passare l'asta per il collegamento nord, più largo (letto mediano 7.4 m), e non per il meandro sud (4.9 m), che resta quindi senza sezioni. È una mia scelta, da confermare.

### Allargamento dei cigli

Il criterio adottato riprende quello dei report e lo adatta a valle di Borgo:

* **a monte di Borgo e sul Brenta vecchio** il corridoio deve misurare almeno 40.10 m, e ogni ciglio si sposta di (40.10 − W)/2;
* **a valle di Borgo** (s > 17 335 m) il corridoio è già di 50–220 m, quindi un minimo di 40 m non ha senso. Lì ogni sponda deve essere larga almeno **16.05 m**, che è la larghezza media di una sponda nel tratto di prova ((40.10 − 8.1)/2). Lo spostamento si calcola sponda per sponda;
* le sponde urbane e i muri di Borgo non si spostano;
* il ciglio resta sempre ad almeno 5 m dalla linea successiva verso l'esterno.

Per non rompere le regioni ho dovuto sistemare alcune linee collegate ai cigli:

* le chiusure dei ponti P13, P17 e P20 (fid 1113–1116, 1421 e 1422) sono state prolungate in linea retta fino ai nuovi cigli;
* le estremità dei cigli fid 17, 1001 e 1061 scorrono sul contorno o sulle linee che non si spostano;
* la nodestring `idrometro_Ponte_Zaccon` è stata prolungata nella sua direzione di 0.86 e 0.80 m. Senza prolungamento, la regione di sponda non sarebbe più rimasta chiusa.

Dopo lo spostamento il grafo ha ancora **173 facce**, come all'origine, senza facce nuove né regioni fuse. Resta solo la faccia con due punti già presente nei dati originali (fid 57 e 58, `muro`).

### Sezioni, bankpoint e regioni

**Posizione.** Per ogni ramo ho generato candidati ogni 0.25 m lungo la linea d'asse e ho scelto la sequenza migliore su tutto il ramo, con passo tra 49.5 e 50.5 m. Le priorità, in ordine:

1. non incrociare nodestring e linee trasversali;
2. ridurre le violazioni della regola dei 5 m;
3. restare vicino a 50 m.

Sul Brenta vecchio anche le sezioni dell'asta contano come ostacoli. Ogni sezione è perpendicolare alla corda della linea d'asse tra s − 1 m e s + 1 m e parte dalla sponda sinistra.

**Bankpoint.** Ho applicato la regola dei report: primo massimo locale con prominenza di almeno 5 cm, ignorando la metà inferiore della sponda, oppure, in mancanza, la cella più alta. Ogni cella attraversata dal profilo viene letta, senza interpolazione. La ricerca resta ad almeno 5 m dal ciglio e a non più di 15 m dalla mezzeria. Dove il letto supera i 30 m vale il limite di 15 m dal piede deciso dall'utente. L'ho usato anche dove la mezzeria, spostata per esempio alle confluenze, lasciava meno di 2 m di ricerca. Questa estensione è una mia scelta.

Ho aggiunto due limiti alla ricerca. Il bankpoint si ferma 0.5 m prima di una nodestring o di una linea interna, come gli edifici di Borgo. Si ferma anche 0.5 m prima del letto di un altro ramo vicino: è successo su 22 lati, soprattutto sul Brenta vecchio.

In quattro casi a Borgo un edificio coincide con il piede della sponda: S16382 dx, S16432 dx, S16533 sx e S16583 dx. Lì la sezione si ferma 0.5 m prima del muro, dentro il letto, e non attraversa il piede.

**Nomi.** Le sezioni prendono il nome dalla progressiva reale, a cinque cifre: `S00050` … `S33940` sull'asta e `V00050` … `V03058` sul Brenta vecchio. Una numerazione nominale come quella dei report, su questa lunghezza, si sarebbe scostata fino a 140 m dalla posizione vera. Le sezioni hanno fid da 64 a 800 e id da 60 a 796.

**Regioni.** Il grafo finale ha 905 facce. Ho aggiunto **733 punti** nelle nuove facce del letto, con gli attributi della regione d'alveo da cui derivano. Il punto originale fid 41 (`source_3_brenta_3`) cadeva a 0.04 m da una nuova sezione ed è stato sostituito da uno nuovo nella stessa regione; tutti gli altri punti originali sono rimasti. I fid 65 e 135, senza geometria fin dall'origine, sono rimasti così.

**File scritti.** Tutti in `layers/`, senza modificare gli originali: l'impronta SHA-256 di `boundary`, `breaklines` e `regioni_ponti` è rimasta identica.

| File | Contenuto |
|---|---|
| `centerline_50m.gpkg` | Le due linee d'asse: `asta_principale` (33 981.6 m) e `brenta_vecchio` (3 058.7 m) |
| `centerpoints_50m.gpkg` | 737 punti d'asse, con i campi `nome`, `stream`, `s_m`, `dist_next` |
| `bankpoints_50m.gpkg` | 1474 bankpoint, con i campi `nome`, `sezione`, `s_m`, `z_dtm`, `dist_cp`, `tipo`, `regola`, `prom` |
| `breaklines_50m.gpkg` | Copia di `breaklines` con 272 feature modificate: cigli allargati e linee collegate |
| `boundary_50m.gpkg` | Le 53 nodestring originali (52 identiche, `idrometro_Ponte_Zaccon` prolungata) più le 737 sezioni |
| `regioni_ponti_50m.gpkg` | 908 righe, di cui 906 con geometria |

La tabella delle 737 sezioni, con quote, tipo, regola, prominenza e lunghezza, è in `docs/Brenta_sections_50m_mesh10.csv`.

### Verifiche

Ho eseguito tutte le verifiche sui file riletti dal disco, con codice separato da quello di produzione.

1. **Conteggi corretti:** `breaklines_50m` 1285, `boundary_50m` 790 (53 + 737), `regioni_ponti_50m` 908, `centerpoints_50m` 737, `bankpoints_50m` 1474.
2. **Nomi e id** delle sezioni tutti univoci.
3. **Struttura dei file:** tipo di geometria e sistema di riferimento invariati, `integrity_check` ok, indice spaziale completo.
4. **Feature non toccate:** identiche all'originale (999 breakline, 52 nodestring, 173 punti regione).
5. **Passo lungo la linea d'asse:** sempre in tolleranza, tra 49.75 e 50.50 m sull'asta e tra 49.50 e 50.50 m sul Brenta vecchio.
6. **Distanza in linea retta tra punti d'asse:** in quattro casi scende sotto i 49.5 m, tutti in curve strette o in punti dove la linea fa una punta. Le coppie partono da s = 1914 (46.68 m), 16180 (48.05 m) e 16231 (49.31 m) sull'asta, e da s = 3008 (48.73 m) sul Brenta vecchio.
7. **Geometria delle sezioni:** perpendicolari alla corda (scarto massimo 6.5·10⁻⁹ gradi), con due vertici, il primo a sinistra, coincidenti con i bankpoint.
8. **Incroci:** nessuna sezione ne incrocia un'altra o una nodestring.
9. **Linee di piede:** 733 sezioni attraversano esattamente le due linee di piede; le quattro contro i muri ne attraversano una.
10. **Punti regione:** il grafo finale ha 905 facce, ognuna con un punto, più la faccia con due punti già presente all'origine.
11. **Quote e distanza dal ciglio:** la quota di tutti i 1474 bankpoint coincide con il valore della cella, e tutti stanno ad almeno 5 m dal ciglio.
12. **Ricalcolo indipendente dei bankpoint** con campionamento a 1 cm: coincidono 1446 punti su 1474. Delle 28 differenze, 26 sono celle attraversate per meno di 1 cm, che il campionamento non vede. Gli altri due casi (S09338 sx e S30831 dx) hanno con buona probabilità la stessa causa, ma non l'ho dimostrato.
13. **Larghezza dopo l'allargamento**, campionata ogni 0.5 m:
    * sull'asta a monte di Borgo il corridoio è sotto i 40 m solo nello 0.17 % dei campioni (59 su 34 669), in punti isolati e all'inizio dell'asta (minimo 34.4 m a s = 1–2 m);
    * a valle di Borgo una sponda è sotto i 16 m solo in punti isolati e negli ultimi metri, tra s = 33 957 e 33 980, dove il corridoio arriva all'uscita e non ci sono sezioni;
    * sul Brenta vecchio il corridoio è sotto i 40 m in 397 campioni su 6112, soprattutto tra s = 2731 e 2910, dove le sponde urbane non si spostano (minimo 31 m), e tra s = 1090 e 1104;
    * i cigli spostati non si intersecano mai con sé stessi. Le 11 linee che risultano incrociare altre linee sono i tagli dei ponti sui piedi di sponda, già presenti nei dati originali (10 coppie), più un caso in cui una linea tocca un vertice.

### Questioni aperte

* **Regola dei 5 m.** In 266 incroci su 1470, distribuiti su 182 sezioni, c'è un vertice di breakline a meno di 5 m. In 40 casi la distanza è sotto 0.5 m, con un minimo di 0.018 m nella sezione S12654: lì è probabile che nascano elementi molto piccoli. Come previsto dalle regole, le linee di piede non sono state toccate.
* **Punti regione vicini alle linee.** Tre nuovi punti stanno a meno di 1 m da una linea, perché le loro regioni sono troppo strette: fid 485 (0.14 m), 504 (0.19 m) e 568 (0.69 m).
* **Confronto con i report.** Non è stato possibile confrontare il metodo con i 60 bankpoint dei report, perché in `layers/` mancano le sezioni e la linea d'asse di allora.
* **Mesh.** La mesh non è ancora stata rigenerata. Va costruita in QGIS/BASEmesh da `breaklines_50m`, `boundary_50m` e `regioni_ponti_50m`, e il blocco `STRINGDEF` va aggiornato con le 737 nuove sezioni.

## 17 novembre 2026

### Punto di partenza

Le richieste dell'utente erano quattro:

* sistemare tutti gli incroci secondo la regola dei 5 m, spostando sempre le breakline e mai le nodestring, e senza spostare i punti d'incrocio;
* risolvere i punti regione troppo vicini alle linee;
* separare i tre rami alla confluenza di Borgo, che un modello 1D non può riprodurre;
* rinominare tutte le sezioni.

Le altre due questioni aperte (passo in linea retta e confronto con i report) sono state lasciate da parte su sua indicazione.

Prima di tutto ho confrontato i file `_50m` con quelli scritti il 9 novembre, per capire cosa avesse già corretto l'utente a mano:

* 21 breakline semplificate nel tratto a monte (E < 679 100), 6 delle quali svuotate, e la breakline 1101 eliminata vicino alla `check_portata_Brenta_nuovo`;
* la nodestring `check_portata_Brenta_nuovo` allungata fino a comprendere anche il canale di destra;
* le sezioni S00151 e S01965 allungate sul lato sinistro, sulla stessa retta, di 2.42 e 1.22 m. In origine i loro estremi sfioravano una breakline a pochi centimetri;
* il punto regione 504 spostato di 4.3 m.

Tutte queste modifiche sono state mantenute. Sullo stato di partenza restavano 264 incroci in violazione della regola dei 5 m.

### Decisioni dell'utente

* **Rami.** I rami diventano tre, ciascuno con la sua lettera: N da Caldonazzo a Borgo, V per il Brenta vecchio, B da Borgo in poi. I rami restano collegati nella mesh 2D; sono le sezioni a fare da estremi dei rami, mentre le condizioni al contorno del modello 1D le imposta l'utente.
* **Nomi.** Il numero di ogni sezione è la sua posizione nel ramo moltiplicata per 50, indipendentemente dalla progressiva reale, che resta nel campo `s_m` di `centerpoints_50m`. Il ramo B parte da B00000.
* **Progressiva.** La progressiva di B parte da zero in B00000; N e V mantengono quella di prima.
* **Ponte Bordignon.** La B00050 deve stare almeno 5 m a monte del ponte.
* **Regola dei 5 m.** Si accetta che una linea si sposti al massimo di 2 m per singola correzione.

### Nuova suddivisione delle sezioni

* **Ramo N:** le prime 321 sezioni dell'asta, fino all'ex S16130, che diventa **N16050**. Geometrie invariate, comprese le due allungate dall'utente. La N16050 è stata allungata verso destra fino a comprendere il canale parallelo (`bed_borgo`). Il nuovo bankpoint destro è stato cercato con la stessa regola, dal piede del canale di destra verso l'esterno, fermandosi 0.5 m prima della striscia di muro. Non c'è un massimo locale, quindi vale la cella più alta, a 0.84 m dal muro (z = 384.79 m). La sezione ora misura 27.3 m e attraversa i due canali e l'isola che li separa.
* **Ramo V:** le prime 60 sezioni del Brenta vecchio, fino all'ex V03008, che diventa **V03000**. Geometrie invariate.
* **Eliminate:** S16180, S16231, la vecchia S16282 e tutte le sezioni a valle, oltre alla V03058.
* **Ramo B:** 354 sezioni nuove, da **B00000** (s = 16 269.75 m sull'asta, 11.75 m più a monte della vecchia S16282) a **B17650**. La B00050 cade a s = 16 319.75 m, 8.2 m prima del ponte e a 5.0 m dai suoi incroci con i piedi di sponda. Le posizioni sono state ottimizzate con lo stesso metodo del 9 novembre (candidati ogni 0.25 m, passo 49.5–50.5 m), aggiungendo una penalità per i piedi a meno di 5 m da un incrocio tra nodestring e breakline. Una soluzione con B00000 32 m più a monte costava meno, ma è stata scartata perché spostava l'inizio del ramo più di quanto chiesto.
* **Riproducibilità.** I bankpoint del ramo B sono stati calcolati con la stessa catena di script. Rilanciata su otto sezioni esistenti, la riproduce esattamente, salvo due lati spostati di 5 e 12 cm (S16382 sx e S16432 sx). Lì la nuova versione applica alla lettera il margine di 0.5 m dagli ostacoli.
* **Limite di ricerca ricostruito.** Il passo che fermava la ricerca 0.5 m prima di nodestring e linee interne non era mai stato salvato come script: l'ho ricostruito. Adesso ferma la ricerca anche prima del piede di un altro letto a qualsiasi distanza. Prima lo faceva solo entro 17 m, e nei tratti a due canali la sezione B01600 attraversava l'isola fino al secondo letto.
* **Sezioni contro gli edifici di Borgo.** B00100, B00150 e B00250 terminano su un lato 0.5 m prima di un edificio. B00200 ha gli edifici su entrambi i lati, quindi non attraversa nessuna breakline.

### Regola dei 5 m

Gli incroci non si spostano mai: ogni punto in cui una sezione o una nodestring incrocia una breakline è stato inserito come vertice fisso della breakline. Prima ancora ho reso espliciti gli 87 innesti a T, cioè le linee che terminavano sul tratto interno di un'altra linea senza un vertice in comune. Senza questo passo, togliere un vertice poteva staccarle e fondere due regioni, come è successo in una prima prova.

Poi, per ogni incrocio:

* i vertici intermedi entro 5 m sono stati tolti;
* i nodi condivisi con altre linee sono stati portati sull'incrocio insieme alle linee collegate;
* quando un nodo stava sul piede opposto, l'ho fatto scorrere lungo la sua linea fino a 5 m.

Ogni singola operazione è stata accettata solo se:

* non deformava la rete di linee di più di 2 m;
* non creava nuovi incroci tra linee;
* non toccava vertici che stanno su una nodestring;
* non avvicinava una linea a un punto regione sotto 1 m, o sotto la sua distanza di prima se era già minore.

Una prima versione senza quest'ultimo controllo portava una linea a 6 cm dal punto originale 57.

Nei letti larghi meno di 5 m l'incrocio con il piede opposto della stessa sezione cade entro 5 m. Quello è un nodo della sezione stessa e non viene contato come violazione.

Due casi sono stati risolti come chiesto per il punto 485:

* **Punto 485:** la breakline 1225, che separa il letto dalla sorgente `source_brenta_nuovo`, è stata portata esattamente sulla N15050 (ex S15120). I suoi estremi scorrono di 0.29 e 0.17 m lungo i piedi. La striscia sottile che conteneva il punto 485 non esiste più.
* **Sorgente `source_3_brenta_3`:** la N11750 (ex S11804) attraversava la striscia di sorgente, larga circa 7 m, delimitata dalle linee 987 e 988. La 987 è stata portata sulla sezione e la 988 fatta scorrere lungo i piedi fino a 5.05 m dagli incroci. La striscia ora è larga circa 5 m.

Sono state modificate 547 breakline: 238 vertici rimossi, 58 nodi portati sugli incroci, 4 nodi fatti scorrere. Restano **9 violazioni** su 1469 incroci, che non si possono risolvere senza spostare nodestring o deformare le linee oltre il limite:

* N16000, a 3.13 e 3.06 m: sono gli incroci della `check_portata_Brenta_nuovo` con i piedi;
* B00000 (4.30 m), B00100 (1.40 m), B00350 (3.38 m) e B00450 (4.22, 4.60 e 4.60 m), tra i muri, le paratoie e gli edifici di Borgo. Per la B00100 la correzione è stata rifiutata perché avrebbe portato una linea a 6 cm dal punto originale 57;
* B13100 (4.37 m).

### Punti regione

Il grafo finale ha **902 facce**, ognuna con un punto, più la coppia 57/58 già presente nei dati originali.

* **Punti tolti:** 31. Tra questi il 485, la cui striscia è sparita, e il 568, rimasto nella faccia del Ponte Bordignon ora che non c'è più una sezione sul ponte. Gli altri 29 sono punti creati il 9 novembre, rimasti doppioni o troppo vicini a una sezione dopo il riposizionamento del ramo B.
* **Punti nuovi:** 28, con gli attributi della regione originale da cui deriva la faccia: 24 `bed`, 3 `bed_borgo` e 1 `sponda_antro`. Quest'ultimo serve all'isola tagliata dalla N16050.
* **Punti originali:** tutti presenti e non spostati, anche quelli nelle strisce di muro larghe meno di 2 m, dove nessun punto può stare a 1 m dalle linee.
* **Punto 504:** quello spostato dall'utente resta, a 1.26 m dalle linee.

### File scritti

Prima di scrivere ho fatto una copia datata (`*_backup_20261117.gpkg`) di ognuno dei sei file `_50m`, verificata con SHA-256. L'utente aveva chiuso i layer in QGIS. Gli originali `breaklines`, `boundary` e `regioni_ponti` non sono stati toccati.

| File | Contenuto |
|---|---|
| `breaklines_50m.gpkg` | 547 linee modificate per la regola dei 5 m e per i punti 485 e `source_3_brenta_3` |
| `boundary_50m.gpkg` | Le 53 nodestring, identiche a prima, più le 735 sezioni N, V e B; 788 feature |
| `regioni_ponti_50m.gpkg` | 905 righe, di cui 903 con geometria |
| `centerline_50m.gpkg` | Tre linee: `N_caldonazzo_borgo` (16 130.0 m), `V_brenta_vecchio` (3 008.3 m), `B_borgo_valle` (17 711.2 m). Nuovi campi `ramo` e `s0_asta`, la progressiva sull'asta da cui parte B |
| `centerpoints_50m.gpkg` | 735 punti; `stream` vale N, V o B; `s_m` è la progressiva nel ramo |
| `bankpoints_50m.gpkg` | 1470 punti. I due lati allungati dall'utente hanno `tipo` e `regola` = `manuale` e la quota della cella DTM nella nuova posizione |

Ho rigenerato anche la tabella `docs/Brenta_sections_50m_mesh10.csv` dai file nuovi. Ha 735 righe e una colonna in più, `ramo`.

Gli script usati sono in `scripts/`, descritti in `docs/scripts/README.md`.

### Verifiche (sui file riletti dal disco, con codice separato)

1. **Conteggi:** breakline 1284, boundary 788 (53 + 735), regioni 905, punti d'asse 735, bankpoint 1470, linee d'asse 3.
2. **Nomi:** N00050–N16050 (321), V00050–V03000 (60), B00000–B17650 (354). Multipli di 50 consecutivi, tutti univoci.
3. **Nodestring:** le 53 non di sezione sono identiche a prima, comprese le modifiche dell'utente.
4. **Sezioni e bankpoint:** ogni sezione ha due vertici, identici ai suoi bankpoint, da sinistra a destra.
5. **Passo:** lungo la linea d'asse sempre tra 49.75 e 50.50 m. In linea retta l'unica eccezione è quella già nota, N01900 (46.68 m).
6. **Ponte Bordignon:** la B00050 sta 8.22 m a monte del ponte lungo la linea d'asse, e a 7.83 m nel punto più vicino.
7. **Incroci tra sezioni:** nessuna sezione ne incrocia un'altra o una nodestring.
8. **Regola dei 5 m:** 9 violazioni su 1469 incroci, quelle elencate sopra.
9. **Incroci fermi:** tutti gli incroci delle sezioni stanno sulle breakline di prima, salvo la 987 e la 1225, che ora coincidono con le sezioni N11750 e N15050. Anche gli incroci tra nodestring e breakline sono rimasti al loro posto.
10. **Breakline:** 717 identiche a prima, 547 modificate. Il campo `id` è invariato.
11. **Grafo finale:** 902 facce, nessuna senza punto. L'unica con due punti è quella preesistente (57/58).
12. **Punti regione originali:** tutti presenti e non spostati.
13. **Struttura dei file:** `integrity_check` ok, sistema di riferimento 25832. Nei sei file l'indice spaziale conta tante voci quante geometrie, tranne `breaklines_50m`: lì 6 geometrie vuote (fid 447, 902, 917, 967, 1209, 1223) non sono indicizzate, esattamente come nel backup.
14. **Originali:** l'impronta SHA-256 di `breaklines`, `boundary` e `regioni_ponti` è invariata.

### Revisione: linee dei muri bloccate ed eccezioni

Dopo aver visto il risultato, l'utente ha deciso che:

* la N16000 resta così, come **eccezione**;
* anche la B13100 diventa un'**eccezione**;
* tutte le breakline che delimitano le regioni con `mat_id` 11 (le 20 strisce `muro` di Borgo, in 19 facce) devono restare **fisse**, cioè com'erano prima della correzione;
* le violazioni che restano le sistema lui a mano.

Le linee dei muri sono 32: quelle che condividono più di 1 cm con il contorno di una faccia di muro, compresi i piedi su cui i muri poggiano. La correzione ne aveva modificate 13.

Ripristinarle una per una non bastava: alcuni nodi condivisi con le linee vicine si erano spostati insieme a loro. Ho quindi rifatto la correzione dei 5 m con queste linee bloccate. Non vi si inseriscono vertici d'incrocio né d'innesto, non si toglie nessun vertice (nemmeno i due doppi già presenti sulla 893) e nessun loro nodo può essere spostato.

Ho riportato i sei file `_50m` allo stato di stamattina usando i backup del 17 novembre, verificati identici, e li ho riscritti. I punti regione, le sezioni e i file d'asse non cambiano rispetto alla versione precedente.

Le breakline modificate ora sono 533, e le 32 linee dei muri sono identiche byte per byte al backup. Restano **15 violazioni** su 1468 incroci:

* le eccezioni: N16000 (3.13 e 3.06 m) e B13100 (4.37 m);
* 12 nella zona dei muri di Borgo, da sistemare a mano:
  * B00000 (3.38 e 3.07 m);
  * B00050 (3.89 m);
  * B00100 (0.07 m);
  * B00150 (4.14 m);
  * B00250 (0.27 m);
  * B00350 (3.38 e 3.17 m);
  * B00400 (4.39 m);
  * B00450 (4.17 e 1.34 m);
  * B00500 (2.92 m).

  B00100 e B00250 hanno un vertice a pochi centimetri dall'incrocio e possono generare elementi molto piccoli.

Ho rifatto le verifiche sui file riletti dal disco, con lo stesso esito di prima. Sono cambiati solo il numero di violazioni (15) e quello delle breakline modificate (533). Il grafo ha sempre 902 facce, ognuna con il suo punto, e gli incroci sono tutti al loro posto.

### Questioni aperte

* **Regola dei 5 m.** Restano le 12 violazioni nella zona dei muri di Borgo (B00000–B00500), che l'utente sistema a mano. N16000 e B13100 sono eccezioni accettate.
* **B00200.** Non attraversa nessuna breakline, quindi non divide il letto: è solo una linea di controllo.
* **Mesh e modello.** La mesh va rigenerata dai file `_50m`. `STRINGDEF` deve elencare le 735 sezioni con i nuovi nomi; i vecchi nomi `S*****` e `V*****` non esistono più.

## 18 novembre 2026

### La richiesta

Mentre sistemava a mano le violazioni di Borgo, l'utente ha chiesto che la sezione **B00400 coincida esattamente con la nodestring `idrometro_Borgo`**. È il punto più importante del modello: lì anche nella realtà si misurano le portate (dai livelli) considerate più affidabili. Per arrivarci tutte le sezioni B vanno spostate verso monte dei circa 16 m che separavano le due linee, senza toccare N e V.

L'utente si aspettava due soli punti delicati, oltre alla zona interna di Borgo che sistema lui: i ponti Bordignon e Filippini. Secondo le sue misure, in entrambi i casi la sezione di valle non doveva finire dentro il ponte.

### Punto di partenza

* Breakline e punti regione erano quelli scritti il 17 novembre.
* Nel boundary l'utente aveva modificato in mattinata sette sezioni B: B00000, B00050, B00100, B00150, B00200, B00250 e B00350. Con lo spostamento queste modifiche si perdono, ma lo stato della mattina è conservato nei backup `*_backup_20261118.gpkg`.
* Le altre 53 nodestring erano identiche a quelle del 17. `idrometro_Borgo` ha due vertici ed è lunga 11.61 m.

### Lo spostamento

`idrometro_Borgo` incrocia la linea d'asse alla progressiva 16 655.68 m dell'asta, mentre la vecchia B00400 stava a 16 672.25 m: lo spostamento è di **16.57 m**.

Un primo tentativo con la programmazione dinamica libera, con la sola B00400 fissata, non andava bene. Dopo qualche chilometro la sequenza tornava sulle posizioni vecchie: 254 sezioni su 354 restavano dov'erano. L'ho scartato perché l'utente aveva chiesto di spostare tutto il ramo.

Ho quindi scritto `dpB2.py`. Ogni sezione ha come obiettivo la sua posizione vecchia meno 16.57 m e si sceglie tra i candidati entro 5 m dall'obiettivo, con un costo di 0.5 per metro di scarto e le stesse penalità di `dpB.py`. La B00400 è proprio la nodestring.

* **Curva stretta attorno alla progressiva 27 470 m.** Spostando tutto di 16.6 m, la coppia B11200–B11250 sta a cavallo della curva. Lungo la linea d'asse distano 50 m, in linea retta solo 47.85 m. Nessuna posizione entro 10 m dall'obiettivo rispetta anche la retta, quindi la distanza in linea retta è diventata una penalità e non più un vincolo rigido. La regola dei 50 ± 0.5 m resta rigida lungo la linea d'asse.
* **Fine del ramo.** Dopo lo spostamento ci sarebbe stato posto per una sezione in più in coda, ma sarebbe caduta a 12 m da `BC_brenta_valle`, ruotata di circa 30° e con il bankpoint destro sul bordo del dominio. Non l'ho aggiunta. Le sezioni B restano 354 e la B17650 sta ora 57.6 m a monte della fine della linea d'asse.

Risultato:

* spostamento tra 15.9 e 17.25 m;
* passo lungo la linea d'asse tra 49.75 e 50.5 m;
* B00000 alla progressiva 16 253.25 m dell'asta (era 16 269.75 m);
* nomi invariati, da B00000 a B17650. La B00400 sta a 402.43 m dall'inizio del ramo.

### I ponti

Nessuna sezione B attraversa una nodestring, tranne la B00400 che coincide con `idrometro_Borgo`. Nessuna cade dentro un ponte.

| Ponte | Sezione a monte | Sezione a valle |
|---|---|---|
| Bordignon | B00050, 24.2 m dal lato di monte | B00100, 20.4 m dal lato di valle |
| Filippini | B16950, 26.3 m dal lato di monte | B17000, 8.8 m dal lato di valle |

Le distanze sono quelle minime tra le linee. Le misure dell'utente erano corrette.

### Bankpoint

Ho rifatto la catena del 17 novembre con le nuove posizioni: `export_B.py` (ora accetta `dpB2.pkl`), `next_bed.py` (3 limiti), `obst.py` (66 limiti) e `bank.py`.

La B00400 è sostituita dalla nodestring in `assemble.py`. I suoi due bankpoint sono gli estremi di `idrometro_Borgo`, con `tipo` `nodestring` e `regola` `idrometro_Borgo`. Le quote lette dal DTM sono 379.763 m a sinistra e 378.068 m a destra.

Le sezioni N e V sono risultate identiche a quelle del 17.

### Regola dei 5 m e punti regione

Ho rifatto la correzione dei 5 m (`fix5.py`, con le 32 linee dei muri bloccate) partendo dalle breakline della mattina del 17, come il giorno prima. Il risultato:

* 535 breakline modificate. Rispetto al risultato del 17 ne cambiano 114, tutte lungo il ramo B;
* le 32 linee dei muri sono identiche al backup;
* nessun incrocio si è spostato.

Restano **11 violazioni su 1471 incroci**:

* l'eccezione N16000 (3.13 e 3.06 m);
* 9 nella zona dei muri di Borgo:
  * B00000 (1.47 m);
  * B00100 (2.34 e 1.05 m);
  * B00300 (2.23 e 2.47 m);
  * B00350 (2.21 m);
  * B00400 (3.57 m);
  * B00450 (2.89 m);
  * B00500 (1.43 m).

  Sei riguardano vertici delle linee dei muri, che sono bloccate. La B00450 riguarda un vertice fisso su una nodestring. Le due della B00300 sono state respinte dai controlli: lo spostamento avrebbe superato i 2 m, oppure avrebbe portato una linea troppo vicino a un punto regione. Quella della B00400 è un vertice della linea di muro 916, a 3.57 m dall'incrocio con `idrometro_Borgo`, quindi c'era già prima.

Con lo spostamento la B13100 non ha più violazioni, quindi l'eccezione non serve più.

Il grafo ha **901 facce**, una in meno del 17: la striscia tra la vecchia B00400 e `idrometro_Borgo` non esiste più. Ogni faccia ha un solo punto, tranne la coppia 57/58 già presente. Rispetto alla mattina del 17 sono stati tolti 55 punti nuovi e aggiunti 51. Tutti i punti originali sono presenti e non sono stati spostati.

### Scrittura e verifiche

Ho seguito questi passi:

1. ho copiato lo stato corrente dei sei layer in `*_backup_20261118.gpkg` e l'ho verificato con `cmp`;
2. ho riportato i layer ai backup del 17 mattina;
3. ho lanciato `write2.py`, che ha trovato i backup del 17 identici.

`verify2.py` sui file riletti dal disco ha dato questi risultati:

* 735 sezioni (N 321, V 60, B 354) con nomi consecutivi;
* le 53 nodestring identiche;
* sezioni coincidenti con i bankpoint;
* passo lungo la linea d'asse tra 49.75 e 50.5 m;
* nessun incrocio tra sezioni;
* un solo incrocio sezione-nodestring, cioè la B00400 sovrapposta a `idrometro_Borgo`;
* nessun incrocio con le breakline perso;
* integrità dei GeoPackage verificata;
* impronte degli originali invariate.

Gli altri due esiti segnalati sono quelli noti: le linee 987 e 1225 posate sulle sezioni e le 6 geometrie vuote delle breakline.

Ho rigenerato `docs/Brenta_sections_50m_mesh10.csv` con il nuovo script `sections_csv.py`. Prima di usarlo ho controllato che, applicato ai backup del 18, riproducesse la tabella del 17: le uniche differenze erano le lunghezze delle sette sezioni modificate a mano in mattinata.

### Questioni aperte

* **Regola dei 5 m.** Restano le 9 violazioni nella zona dei muri di Borgo (B00000–B00500), che l'utente sistema a mano. La N16000 resta un'eccezione.
* **Passo in linea retta B11200–B11250:** 47.85 m nella curva stretta, da confermare come eccezione al pari della N01900.
* **Fine del ramo B:** la B17650 sta a 57.6 m dalla fine della linea d'asse.
* **Mesh e modello.** La mesh va rigenerata dai file `_50m`, e `STRINGDEF` deve usare i nomi nuovi. La B00400 ha la stessa geometria di `idrometro_Borgo`, quindi va verificato come BASEmesh e BASEMENT trattano due nodestring coincidenti.

## 18 novembre 2026, pomeriggio: Borgo sistemato a mano, attributi ed eccezioni

### Cosa ha fatto l'utente

L'utente ha sistemato a mano in QGIS le sezioni nella zona dei muri di Borgo. Rispetto alla scrittura della mattina:

* sono cambiate 11 sezioni: B00000, B00050, B00150, B00200, B00250, B00300, B00350, B00400, B00450, B00500 e B00550;
* B00400 e `idrometro_Borgo` sono state allungate insieme verso destra (da 11.61 a 13.15 m) e restano coincidenti;
* molte sezioni ora terminano esattamente sulle linee dei muri o sulle nodestring degli edifici, invece di fermarsi 0.5 m prima;
* B00300 è stata spostata di circa 6 m: il suo punto d'asse è salito di 3.36 m;
* breakline e punti regione non sono cambiati.

### Centerpoint e bankpoint

Con il nuovo script `sync_cp_bp.py` ogni punto d'asse diventa l'intersezione della sezione con la linea d'asse del suo ramo. Da lì si ricalcolano `s_m`, `dist_next` e `dist_cp`. Un bankpoint il cui vertice si è spostato prende `tipo` e `regola` `manuale` e la quota della cella del DTM; per la B00400 diventa `nodestring`/`idrometro_Borgo`.

* **Bankpoint:** ne cambiano 20, tutti nelle sezioni modificate.
* **Punti d'asse:** cambiano B00300 (3.36 m), B00150, B00200, B00250, B00350, B00400 e B00500 (1–5 mm), più N00150 (2.5 cm) e N01950 (5 mm). Queste ultime due sono le sezioni modificate a mano prima del 17 novembre, che non passavano più esattamente per il loro punto d'asse.
* **Linea del ramo B:** non cambia, perché la B00000 incrocia l'asta nello stesso punto.

`write3.py` ha scritto i tre layer dopo i backup `*_backup_20261118b.gpkg` e ha letto 20 quote dal DTM.

### Controllo di tutti gli attributi e delle regioni

Il nuovo `verify3.py` controlla sui file riletti dal disco ogni attributo di boundary, linee d'asse, punti d'asse, bankpoint e punti regione. Alla prima esecuzione ha trovato quattro problemi, nati tutti dalle modifiche a mano:

1. **Quota della B00300.** Il primo vertice aveva z = 381.76, preso agganciandolo a `edificio_borgo_sx_2`. Le sezioni devono avere z = m = 0. Le quote diverse da 0 di `link_borgo_valle`, `edificio_borgo_sx_1`, `edificio_borgo_sx_2` e delle breakline 971, 1125, 1127 e 1135 ci sono già nei dati originali, e le ho lasciate.
2. **B00400.** Allungata, incrociava la breakline 895 a 2.0 mm dal nodo delle linee 894/895, cioè il vecchio estremo dell'idrometro.
3. **B00500.** Ruotata, incrociava la 895 a 1.2 mm da un suo vertice.

   Nei casi 2 e 3 la mesh avrebbe avuto un lato di un paio di millimetri.
4. **Punti regione.** Prolungando le sezioni fino ai muri si sono chiuse 5 nuove facce di letto tra B00100 e B00400, da 490 a 880 m², senza punto regione. Il grafo è passato da 901 a 906 facce.

Con il nuovo `fix_manual.py`, poi scritto da `write3.py` dopo i backup `*_backup_20261118c.gpkg`:

* ho portato a 0 la quota della B00300;
* ho spostato i due vertici di breakline sull'incrocio (2.0 e 1.2 mm), secondo la regola per cui si sposta la breakline e mai la nodestring. Nessuna delle due linee è un muro bloccato;
* ho aggiunto 5 punti `bed_borgo` (`mat_id` 13, `max_area` 5, fid 972–976) nel polo di inaccessibilità di ogni faccia, a 4.9–7.1 m dai bordi. Gli attributi vengono dalla regione originale del luogo, il fid 134.

Ho poi rilanciato `sync_cp_bp.py`, che non ha trovato nulla da cambiare, e i controlli.

**Esito finale di `verify3.py` e `verify3_dtm.py`**

* **Conteggi:** 53 nodestring e 735 sezioni con nomi, fid e id regolari; 735 punti d'asse, 1470 bankpoint, 3 linee d'asse e 909 righe di punti regione.
* **Sezioni:** sono tutte a due vertici, con z = 0 e orientate da sinistra a destra. Nessuna incrocia un'altra sezione.
* **Contatti con le nodestring:** la B00400 coincide con `idrometro_Borgo`. B00150, B00200, B00250, B00300 e B00350 terminano su una nodestring di edificio senza attraversarla.
* **Punti d'asse:** stanno tutti sulla loro sezione e sulla linea d'asse, con `s_m` e `dist_next` coerenti.
* **Bankpoint:** coincidono tutti con i vertici delle sezioni. `s_m`, `dist_cp`, `tipo`, `regola` e `prom` sono coerenti, e `z_dtm` è uguale alla cella del DTM per tutti i 1470 punti, con differenza massima 0.
* **Tipi di bankpoint:**
  * `max` 1028 (713 `mid`, 315 `toe15`);
  * `fallback` 419;
  * `manuale` 21 (19 a Borgo, più N00150 sx e N01950 sx);
  * `nodestring` 2 (B00400).
* **Punti regione:**
  * 906 facce, ognuna con un punto, tranne la coppia 57/58 già presente; nessun punto fuori dalle facce;
  * geometrie nulle solo ai fid 65 e 135, come negli originali;
  * i punti originali sono presenti, non spostati e con gli stessi attributi, tranne il 41 sostituito il 9 novembre;
  * nessun attributo nullo e nessuna combinazione di attributi che non esista negli originali;
  * a meno di 1 m dalle linee ci sono solo punti originali nelle strisce dei muri;
  * l'unico nuovo punto con un nome diverso da quello della regione originale nello stesso luogo è il 504, sistemato dall'utente il 17.
* **GeoPackage:** l'integrità è a posto e le impronte degli originali sono invariate.
* **Rimasto fuori dalle eccezioni:**
  * **11 incroci a Borgo con un vertice di una linea dei muri entro 5 m:** B00000 (1.47 m), B00100 (2.34 e 1.05 m), B00150 (2.47 m), B00200 (2.18 m), B00300 (3.21, 0.87 e 0.87 m), B00400 (3.57 m), B00450 (2.89 m) e B00500 (1.42 m). Quei vertici sono bloccati;
  * **tre passi lungo la linea d'asse oltre i 50.5 m di 4–5 mm:** N01950–N02000, B00150–B00200 e B00450–B00500.

  Nessun altro incrocio ha vertici entro 5 m.

Ho rigenerato `docs/Brenta_sections_50m_mesh10.csv` con `sections_csv.py`.

### Eccezioni

L'utente ha fissato l'elenco delle eccezioni, che comprende tutte e sole queste sezioni:

* **regola dei 5 m:** N16000;
* **passo tra sezioni:**
  * N01900–N01950 (46.68 m in linea retta);
  * B11200–B11250 (47.85 m in linea retta);
  * B00250–B00300–B00350, perché la B00300 è stata spostata a mano (47.14 e 53.61 m lungo la linea d'asse).

La B13100 non è più un'eccezione. Le stesse eccezioni sono scritte in `verify3.py` e in `dx_dev.py`.

### Revisione: incroci vicini ai muri accettati come eccezioni

L'utente ha accettato come eccezioni della regola dei 5 m gli 11 incroci di Borgo che hanno un vertice di una linea dei muri entro 5 m. Riguardano le sezioni B00000, B00100, B00150, B00200, B00300, B00400, B00450 e B00500. La categoria della regola dei 5 m comprende quindi la N16000 e queste otto sezioni; la categoria del passo resta invariata.

Ho aggiornato le eccezioni in `verify3.py` e in `dx_dev.py`. `verify3.py` ora conferma che gli incroci entro 5 m sono esattamente quelli delle eccezioni. Resta segnalato solo il controllo del passo, per le tre coppie a 50.504–50.505 m.

### Analisi statistica del passo tra le sezioni

L'analisi del passo tra sezioni consecutive (analisi 1 su dx_dev, analisi 2 su dx_dev_abs), con tabelle e figure, è in [Brenta_analisi_passo_50m.md](Brenta_analisi_passo_50m.md).

### Questioni aperte

* **Passi di 50.504–50.505 m** lungo la linea d'asse in N01950–N02000, B00150–B00200 e B00450–B00500: superano la tolleranza di 4–5 mm per effetto delle modifiche a mano.
* **Mesh e modello.** La mesh va rigenerata dai file `_50m` e `STRINGDEF` va aggiornato. Va anche verificato come BASEmesh tratta la B00400 coincidente con `idrometro_Borgo` e le sezioni che terminano sulle nodestring degli edifici.

## 19 novembre 2026

### Documentazione allineata

In `Brenta_regole_e_metodo.md` due dati non erano aggiornati: le righe di `regioni_ponti_50m`, ferme a 905, e il numero di sezioni nel CSV, indicato come 737 invece di 735. Li ho corretti.

### Punti regione: controllo e pulizia

L'utente ha chiesto di tenere in `regioni_ponti_50m` solo i punti con geometria valida e di controllare che ci sia un solo punto per regione e che il layer si possa usare direttamente per la mesh.

Per il controllo ho scritto `check_regions.py`, che costruisce il grafo planare in modo diverso da `verify3.py`:

* noding con `shapely.node`;
* eliminazione dei segmenti sovrapposti;
* aggancio esplicito a 1 mm delle estremità che toccano il tratto interno di un'altra linea.

Questi innesti a T sono 206. Le estremità distano dalla linea 10⁻¹¹–10⁻⁹ m e, se non si collegano, il grafo risulta aperto e diverse regioni si fondono. Una prima versione dello script, senza l'aggancio, dava infatti risultati sbagliati.

Sul layer del 18 novembre l'esito è stato questo:

* 909 righe: 907 punti e i due fid 65 e 135 senza geometria;
* nessun punto con geometria non valida o con Z, e nessun attributo nullo;
* una sola faccia con due punti, la 57/58 (`muro`, attributi identici);
* i 20 punti con `buco` uguali agli originali.

Decisione dell'utente: eliminare i fid 65, 135 e 58.

Con il nuovo `drop_regions.py` ho fatto il backup `regioni_ponti_50m_backup_20261119.gpkg`, verificato identico al file di partenza, e ho eliminato le tre righe in un'unica transazione.

### Verifiche (sul file riletto dal disco)

1. **Conteggi e struttura:** 906 righe, tutte con geometria `Point`, EPSG:25832, campi invariati. `integrity_check` ok, indice R-tree e `gpkg_ogr_contents` a 906.
2. **Righe rimaste:** identiche al backup per geometria e attributi. Mancano solo i fid 58, 65 e 135.
3. **Grafo (`check_regions.py`):** 911 facce, di cui 906 con un punto ciascuna. Nessuna faccia ha più di un punto e nessun punto cade fuori dalle facce.
4. **Facce senza punto:** sono 5 strisce larghe meno di un micrometro, non regioni vere (vedi più sotto).
5. **Robustezza:** con le coordinate delle linee arrotondate a 1 mm e a 1 cm nessun punto cambia faccia.
6. **Distanza dalle linee:** 26 punti stanno a meno di 1 m da una linea. Sono tutti originali, nelle strisce dei muri e del pilone; il minimo è 0.35 m.
7. **Originali:** le impronte SHA-256 di `breaklines`, `boundary` e `regioni_ponti` sono invariate.

In `verify3.py` ho aggiornato i valori attesi: nessuna faccia con più punti e nessuna riga senza geometria. Il file `mat11_lines.json` non c'era più, quindi ho ricostruito l'elenco delle 32 linee dei muri dai backup del 17 novembre, con la stessa logica di `prep_inputs_nvb.py`.

Rilanciato, `verify3.py` dà 906 facce, ognuna con un punto. I punti regione, gli attributi e l'integrità dei sei GeoPackage sono a posto. L'unico controllo segnalato è quello del passo, per le tre coppie note a 50.504–50.505 m.

### Strisce alle chiusure dei ponti

Le 5 facce senza punto stanno dove le breakline di chiusura dei ponti, prolungate il 9 novembre fino ai nuovi cigli, corrono accanto alle nodestring dei ponti a circa 10⁻⁸ m di distanza:

* 1113 lungo `P17_monte` (due strisce);
* 1116 lungo `P20_valle`;
* 1118/1124 lungo `P27_valle`;
* 1421 lungo `P13_monte_idrometro_Ponte_Cervia`.

Negli originali non ci sono. La mesh del 10 novembre (`mesh/10_quality-mesh.2dm`, 790 nodestring, quindi costruita sulla geometria del 9 novembre) le ha già incontrate: in quei punti non ha elementi anomali, con area minima da 1.6 a 2.4 m² e 0.10 m² a P13. Dalla stessa mesh si vede che i punti con `buco` sono trattati come buchi, perché il materiale 0 non compare.

### Breakline dei ponti sovrapposte alle nodestring

Su richiesta dell'utente ho eliminato le 5 strisce. In origine ogni breakline di chiusura era una copia esatta della nodestring del ponte, con gli stessi due vertici. Il 9 novembre è stata prolungata oltre i due estremi. In seguito il tratto in comune ha perso i vertici della nodestring e ha preso vertici intermedi a 10⁻¹¹–10⁻¹⁰ m da essa.

Con il nuovo `fix_bridges.py`:

* nel tratto in comune, le breakline 1113 (`P17_monte`), 1116 (`P20_valle`), 1118 (`P27_valle`) e 1421 (`P13_monte_idrometro_Ponte_Cervia`) hanno ora esattamente i due vertici della nodestring, senza vertici intermedi. I prolungamenti sono invariati;
* la 1124, che tocca solo l'estremo di `P27_valle`, ha quel vertice portato esattamente sull'estremo;
* le nodestring non sono state toccate.

Il vertice tolto alla 1113 nel punto dove arrivano le breakline 567 e 1050 rende quelle due linee un innesto a T, a 5·10⁻¹¹ m dal tratto. È la stessa situazione dei dati originali.

Prima di scrivere ho controllato che:

* lo spostamento massimo fosse 3.5·10⁻¹⁰ m;
* non nascessero nuovi incroci;
* nessun punto regione si avvicinasse alle linee;
* nessuna delle linee fosse fra quelle dei muri bloccate.

Ho anche fatto una prova del grafo su una copia. Poi `write3.py` ha scritto le 5 geometrie dopo il backup `breaklines_50m_backup_20261119b.gpkg`.

### Verifiche (sui file riletti dal disco)

1. **Breakline:** cambiate solo le 5 indicate. Fid e attributi sono invariati, ognuna resta in una sola parte, e i vertici delle nodestring sono presenti esattamente.
2. **`check_regions.py`:** 906 facce, nessuna striscia, nessuna faccia senza punto o con più punti. Il risultato è identico con le coordinate arrotondate a 1 mm e a 1 cm.
3. **`verify3.py`:** 906 facce con un punto ciascuna. Per la regola dei 5 m restano solo le eccezioni note. Gli incroci delle sezioni e l'integrità dei GeoPackage sono invariati. L'unico controllo segnalato resta quello del passo, per le tre coppie a 50.504–50.505 m.
4. **Originali:** le impronte SHA-256 sono invariate.

## 19 novembre 2026, sera: allineamento dopo la mesh definitiva

Per generare la mesh definitiva l'utente ha modificato a mano in QGIS 8 sezioni: V01050, V02950, B00000, B00250, B00450, B00950, B07700 e B12600. Ha anche modificato 30 breakline e la nodestring `P13_monte_idrometro_Ponte_Cervia`. Breakline, boundary e punti regione non sono stati toccati da me (impronte SHA-256 uguali prima e dopo).

### Centerpoint, bankpoint e linee d'asse

`sync_cp_bp.py` ha confrontato le sezioni con i layer salvati:

* **bankpoint:** ne cambiano 8, uno per sezione modificata, tutti con `tipo` e `regola` `manuale`. Gli spostamenti vanno da 0.02 m (B00950 dx) a 5.58 m (B12600 sx);
* **B00000:** si è spostata di 0.48 m verso monte lungo l'asta (s0_asta da 16 253.250 a 16 252.770 m). La linea d'asse B è stata ritagliata di nuovo, e `s_m` di tutte le sezioni B è aumentato di 0.48 m;
* **centerpoint:** si spostano di qualche millimetro o centimetro quelli delle sezioni modificate (al massimo 3.9 cm, V02950; 0.48 m la B00000 lungo l'asta).

`write3.py` ha scritto linee d'asse, centerpoint e bankpoint dopo il backup `*_backup_20261119c.gpkg` e ha letto dal DTM le 8 quote nuove. Rilanciato, `sync_cp_bp.py` dà zero cambiamenti. Ho anche rigenerato `docs/Brenta_sections_50m_mesh10.csv`.

### Eccezioni

Su indicazione dell'utente ho aggiunto alle eccezioni (in `verify3.py`, `dx_dev.py` e al §14 bis delle regole):

* **regola dei 5 m:** N02150 (nodo delle breakline 210 e 1232 a 1.00 m dall'incrocio) e B12600 (estremi a 1.5 mm e 0.2 mm da un vertice delle breakline 1316 e 1317);
* **passo:** V01050–V01100 (50.517 m), B00450–B00500 (50.502 m) e B00900–B00950 (50.509 m), dovute alle sezioni modificate.

Le altre sezioni modificate non hanno bisogno di eccezioni: V02950, B07700 rispettano tutte le regole, mentre B00000, B00250 e B00450 lo erano già (per B00000 e B00450 sono cambiate le distanze dai vertici dei muri: 2.34 m e 1.26/2.89 m).

### Verifiche (sui file riletti dal disco)

1. **`verify3.py`:** conteggi, nomi, geometrie delle sezioni, linee d'asse, centerpoint e bankpoint corretti; 906 facce con un punto ciascuna; integrità dei sei GeoPackage a posto. Restano segnalati:
   * il passo di N01950–N02000 (50.505 m) e B00150–B00200 (50.504 m), già noti;
   * la regola dei 5 m alla N15150: il nodo comune alle breakline 866 e 1151, modificate dall'utente, sta a 3.86 m dall'incrocio. Non l'ho aggiunta alle eccezioni senza conferma.
2. **`verify3_dtm.py`:** le 1470 quote dei bankpoint coincidono con il DTM.
3. **Impronte SHA-256:** invariate per breaklines_50m, boundary_50m, regioni_ponti_50m e per gli originali.

### Mesh definitiva: lati minuscoli alla B12600

Agli estremi della B12600 la mesh (`10_quality-mesh.2dm` e `10_computational-mesh.2dm`, 519 726 nodi) ha nodi a 0.2 mm e circa 1.5 mm l'uno dall'altro: il lato più corto di tutta la mesh è 0.2 mm. Nascono perché gli estremi della sezione cadono vicinissimi, ma non sopra, a un vertice delle breakline 1316 e 1317. In BASEMENT un lato così corto può ridurre molto il passo temporale.

### Analisi del passo

Ho rilanciato `dx_dev.py` e `dx_dev_fig.py` e aggiornato [Brenta_analisi_passo_50m.md](Brenta_analisi_passo_50m.md). Le coppie escluse passano da 19 a 27. Con tutte le coppie i risultati quasi non cambiano (dx_dev_abs 0.1641). Senza eccezioni dx_dev_abs vale 0.0854, e nel ramo N il caso peggiore diventa N01550–N01600 (0.045), perché N02100–N02150 ora è esclusa.

## 19 novembre 2026, sera: B12600 corretta ed eccezioni definitive

L'utente ha corretto le breakline 1316 e 1317 alla B12600 e rigenerato la mesh. Ho controllato i layer:

* le sezioni non sono cambiate: `sync_cp_bp.py` dà zero cambiamenti per centerpoint e bankpoint;
* la B12600 non ha più vertici di breakline entro 5 m dagli incroci, quindi l'ho **tolta dalle eccezioni**;
* `check_regions.py` dà 906 facce con un punto ciascuno, senza strisce, anche con le coordinate arrotondate a 1 mm e 1 cm.

**Nota:** i file `mesh/10_quality-mesh.2dm` e `mesh/10_computational-mesh.2dm` presenti sul disco sono ancora quelli delle 16:28 e 16:32 e hanno ancora i lati di 0.2 mm alla B12600. La mesh rigenerata non è ancora stata salvata in quella cartella.

Su indicazione dell'utente ho aggiunto alle eccezioni tutte le osservazioni ancora aperte:

* **regola dei 5 m:** N15150 (3.86 m, breakline 866 e 1151);
* **passo:** N01950–N02000 (50.505 m) e B00150–B00200 (50.504 m).

### Verifiche (sui file riletti dal disco)

1. **`verify3.py`:** tutti i controlli `OK`; le violazioni del passo e della regola dei 5 m sono esattamente le eccezioni.
2. **`verify3_dtm.py`:** le 1470 quote dei bankpoint coincidono con il DTM.
3. **Analisi del passo:** l'ho rilanciata con le eccezioni definitive. Le coppie escluse restano 27: entrano N15100–N15150 e N15150–N15200, ed escono B12550–B12600 e B12600–B12650. Senza eccezioni dx_dev_abs resta 0.0854.


## 20 novembre 2026: toolkit generico delle sezioni (base per una futura skill)

Su richiesta dell'utente ho preparato in [`skills/river-cross-sections/`](../skills/river-cross-sections/README.md) il materiale per una futura skill di creazione delle sezioni, tutto in inglese. Non è ancora una skill. `scripts/`, `docs/` e i layer del progetto non sono stati modificati, e nessuno script è stato cancellato.

* **Cartella di lavoro:** è quella che contiene `rcs_config.json`; tutti i percorsi sono relativi a essa. Nomi, campi, rami, soglie ed eccezioni del caso stanno nella configurazione, non nel codice. La configurazione del Brenta è `skills/river-cross-sections/reference/brenta/rcs_config.json` ed è ora l'unico posto in cui sono elencate le eccezioni.
* **Livello A (generico):** 21 script in `skills/river-cross-sections/scripts/`, con le schede in inglese. `write3.py` assorbe anche le funzioni di `write2.py`; `init_outputs.py` e `locked_lines.py` sono nuovi.
* **Livello B (dipende dal caso):** 17 script originali copiati senza modifiche in `skills/river-cross-sections/reference/brenta/scripts/`, con le schede tradotte.
* **Esclusi:** gli script superati, quelli esplorativi e l'analisi del passo (`dx_dev`), che andrà in uno strumento separato.

### Verifiche

Ogni script è stato confrontato con l'originale sugli stessi dati, in cartelle di prova usa e getta: `verify3`, `verify3_dtm`, `check_regions`, `sections_csv`, `sync_cp_bp`, `fix_manual`, `drop_regions`, `locked_lines` e `graph` danno risultati identici; `write3` scrive gli stessi layer degli originali; gli script della pipeline sono identici su ingressi ricostruiti, perché i file intermedi di novembre non esistono più. `check_bp` ha avuto solo una prova di funzionamento.

**Nota sui layer attuali:** `verify3` (originale e nuovo) segnala 909 facce, una senza punto regione (247.7 m²), e due punti nuovi `sponda_nat` con `max_area` 2.0, una combinazione che non esiste tra gli originali. Sono modifiche dell'utente successive al 19 novembre sera; i layer non sono stati toccati.

## 20 novembre 2026, pomeriggio: la skill `river-cross-sections`

Su richiesta dell'utente il materiale è diventato una skill completa, in inglese, in [`skills/river-cross-sections/`](../skills/river-cross-sections/SKILL.md). È installata con un collegamento simbolico in `~/.claude/skills/river-cross-sections`, quindi la cartella vera resta nel repo. I layer, `scripts/` e `docs/` del progetto non sono stati modificati.

* **Istruzioni dell'utente incluse:** ruoli delle cartelle con azioni consentite e vietate; informazioni mancanti cercate nel materiale o chieste; piano e domande alla prima interazione (passo, distanza dei nodi vicini, regioni bloccate, fisse e modificabili); "regola dei 5 m" rinominata **regola dei nodi vicini**, con la distanza scelta dall'utente; nessun angolo sotto i 30° dopo le modifiche alle linee; definizione esplicita dei bankpoint; nessun riferimento alle analisi statistiche.
* **Livello B generico:** linea d'asse, allargamento e posizionamento delle sezioni sono ora script generici guidati dalla configurazione (`centerlines`, `widening`, `reaches`, `anchors`). Sul Brenta riproducono gli originali: linea d'asse e allargamento bit per bit; posizionamento 340/340, 319/320 e 58/58 sezioni non modificate a mano, con i pesi originali.
* **Script nuovi:** `check_angles.py` (regola dei 30°), `check_mesh.py` (controllo del `.2dm`), `widen_payload.py` (scrittura dell'allargamento).

### Cosa trovano i nuovi controlli sui dati attuali del Brenta

1. `check_angles.py`: 2 angoli nuovi sotto i 30°: breakline 853/1126 a 17.3° vicino a (689818, 5102909), sezione B01750 sulla breakline 1367 a 27.5° vicino a (691509, 5102701). Gli elementi più distorti della mesh (15.9° e 22.5°) cadono negli stessi punti.
2. `check_mesh.py` su `mesh/10_quality-mesh.2dm`: 38 elementi con materiale 0, centrati in (689502, 5103002), cioè nella faccia senza punto regione segnalata da `verify3`; la mesh è più vecchia dell'ultima modifica dei layer; il lato più corto è 0.55 m (i lati di 0.2 mm alla B12600 non ci sono più).
3. `verify3.py`: tutto il resto invariato (22 controlli `OK`), con i due punti regione `sponda_nat` con `max_area` 2.0 già segnalati.

## 24 novembre 2026: sezioni in due rami, V e B

Su richiesta dell'utente i rami passano da tre a due. Il ramo V resta uguale, con in più la **V00000**, cioè la nodestring `divergenza_valle_brenta_vecchio` rinominata. Il ramo **B** va da Caldonazzo a valle. Lo script è [merge_vb.py](scripts/merge_vb.md); calcoli, scrittura e verifiche usano gli script della skill `river-cross-sections`.

* **Il problema del passo.** Tra la N16050 (s 16130.0) e la B00000 (s 16252.77) c'erano 122.77 m. Con due sezioni nuove la N16050 sarebbe finita a 22–25 m dalla N16000. Su indicazione dell'utente **tutte** le vecchie N sono state spostate verso monte della stessa quantità, **27.23 m**, quindi il passo tra loro non cambia. La vecchia N16050 cade così 150 m a monte della vecchia B00000, e le due sezioni nuove (B16050, B16100) stanno a 50.0 m esatti.
* **Nomi** (scelti dall'utente): B00000 è la prima sezione, a 23.02 m dal BC di Caldonazzo. Le vecchie N diventano B con numero −50 (N00050 → B00000, N16050 → B16000); le vecchie B diventano B con numero +16150 (B00000 → B16150, B00400 → B16550 su `idrometro_Borgo`, B17650 → B33800).
* **Vecchie N:** ricalcolate nelle nuove posizioni con il metodo della skill: perpendicolari alla corda, piedi e cigli dai layer attuali, bankpoint con `next_bed`, `obst` e `bank`. Prima ho verificato il calcolo sulle posizioni N attuali: 636 bankpoint su 642 tornano uguali entro 1 cm. Le differenze sono i due bankpoint manuali (N00150 sx, N01950 sx), il prolungamento della N16050 nel canale di destra e tre scarti di 1–5 cm.
* **Vecchie B:** geometria e attributi invariati; cambiano solo nome e progressiva, ora misurata da Caldonazzo.
* **Ramo V:** la linea d'asse è prolungata di 2.356 m fino alla V00000, quindi tutte le progressive V crescono di 2.356 m. I bankpoint della V00000 sono gli estremi della nodestring (`nodestring`, regola `V00000`).
* **Punti regione:** 68 tolti e 70 aggiunti, solo nelle facce toccate dalle sezioni. Tra quelli tolti ci sono l'originale 47, a 0.11 m da una sezione spostata e sostituito, e i punti 921 e 932, che erano doppioni dopo la rimozione del prolungamento della vecchia N16050. Il punto per la faccia senza punto creata dall'utente (247.7 m², vicino a 689500, 5103012) **non** è stato aggiunto, perché non dipende dalle sezioni.
* **Scrittura:** `write3.py` della skill, backup `20261124a` (boundary, regioni_ponti, centerline, centerpoints, bankpoints) e `20261124b` (correzione della regola dei bankpoint V00000). Le breakline non sono state toccate. Configurazione della skill per lo stato V/B: [rcs_config_brenta_vb.json](rcs_config_brenta_vb.json).
* **Skill aggiornata:**
  * `write3.py`: nuova chiave `rename`; la sostituzione delle sezioni non tocca più i fid sotto `first_fid`;
  * `verify3.py`: la regola `nodestring` di un bankpoint si cerca fra tutte le nodestring;
  * `regions2.py`: non si ferma più se un punto da riportare non esiste.

### Verifiche (skill, file riletti dal disco, eccezioni vuote)

1. Conteggi: 52 nodestring + 738 sezioni, 738 centerpoint, 1476 bankpoint, 2 linee d'asse. Nomi, geometrie, verso sx→dx, centerpoint, bankpoint e integrità dei GeoPackage sono `OK`.
2. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: le quote coincidono con il DTM.
3. Ognuna delle 323 sezioni ricalcolate incrocia esattamente due breakline, nessuna nodestring e nessun'altra sezione.
4. `check_regions.py`: 911 facce, una sola senza punto (quella dell'utente), stabili all'arrotondamento a 1 mm e a 1 cm.
5. Fid della V00000: resta 22, fuori dal blocco delle sezioni. La riga 3 di `verify3` dà quindi `**CHECK**`: è atteso.

### Da mappare con l'utente (eccezioni e casi da sistemare a mano)

* **Passo lungo la linea d'asse.** Le vecchie eccezioni con i nomi nuovi: B01900–B01950, B16300–B16350, B16400–B16450–B16500, B16600–B16650, B17050–B17100 e V01050–V01100. In più la nuova **V00000–V00050, 52.36 m**.
* **Passo in linea retta.** Nuove curve strette dopo lo spostamento: B02100–B02150 (47.3 m), B02250–B02300 (42.5 m) e B16050–B16100 (49.1 m). Restano B01900–B01950 (48.1 m) e B27350–B27400 (47.9 m).
* **Regola dei nodi vicini:**
  * 153 incroci in 101 sezioni: 100 del vecchio N spostato e la V00000. Le breakline erano state ripulite attorno ai vecchi incroci, non ai nuovi; serve rilanciare la regola sulle breakline;
  * ai muri di Borgo: B16100 (nuova, 3.95 m), più le vecchie eccezioni con i nomi nuovi.
* **Breakline posate sulle vecchie sezioni:** la 1225 (sulla vecchia N15050) e la striscia della sorgente 987/988 (sulla vecchia N11750) ora non coincidono più con nessuna sezione.
* **Facce strette:** due facce in cui il punto nuovo può stare solo a 0.33 m (B06800) e a 0.52 m (B08900) dalle linee, e il punto `source_3_brenta_3` nuovo (fid 1021) vicino alla B11650.
* **Lavoro manuale perso:** le correzioni a mano delle vecchie N00150 sx e N01950 sx, e il prolungamento della N16050 nel canale di destra.
* **Angoli sotto i 30°:** invariati, cioè 853/1126 (in lavorazione dall'utente) e 1367/B17900 (ex B01750).
* **Già presenti prima:** la faccia senza punto e i due punti `sponda_nat` con `max_area` 2.0.

## 24 novembre 2026, mattina: sezioni modificate a mano e regola dei nodi vicini a 2 m

L'utente ha modificato a mano V03000, B15900, B15950, B16000, B16050 e B16100. Nella stessa sessione in QGIS sono state cambiate anche breakline e punti regione, e tolte le nodestring `link_borgo_monte` e `link_borgo_valle`; le nodestring sono ora 50. Ho lavorato a layer chiusi, con gli script della skill e `docs/rcs_config_brenta_vb.json`.

1. **Linea d'asse V.** Era tagliata alla vecchia V03000, quindi la V03000 spostata non la incrociava più. L'ho prolungata fino alla confluenza: è l'intera `brenta_vecchio` più i 2.36 m fino alla V00000. Backup `20261124c`. La regola vale anche per la skill: una linea d'asse arriva alla fine della sua linea d'origine.
2. **Bankpoint.** `sync_cp_bp.py` trova le 6 sezioni modificate: 7 bankpoint diventano `manuale`, con la quota della cella DTM, e i centerpoint si spostano di pochi millimetri. Backup `20261124d`. Rilanciato, dà 0 cambiamenti.
3. **Regola dei nodi vicini: raggio 2 m.** Il vertice vicino si sposta sull'incrocio invece di crearne uno nuovo (`snap_near_nodes.py`, nuovo script della skill).
   * 66 vertici spostati, al massimo di 2.0 m, e 1 eliminato vicino alla V00000. Le linee collegate seguono il vertice. Backup `20261124e`.
   * Poi altri 2 vertici a 0.8 mm (V03000) e 0.1 mm (B02750) dall'incrocio. Backup `20261124f`.
   * Le violazioni scendono da 153 (a 5 m) a 10 (a 2 m).

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: le 1476 quote coincidono con il DTM.
2. `snap_near_nodes.py` rilanciato: nessuno spostamento. `fix_manual.py`: nessun vertice da spostare.
3. Regola dei nodi vicini (2 m): restano 10 violazioni.
   * 6 su linee dei muri bloccate: B15950, B16250, B16450 (due), B16600 e B16650.
   * 4 rifiutate: alla B06800 il vertice sta su un'altra nodestring o sezione; alla B08900 c'è un punto regione nell'area spostata e si formerebbe un angolo di 7.3°.
4. `check_angles.py`: nessun angolo nuovo oltre ai due già noti (853/1126 e 1367/B17900).
5. `check_regions.py`: 916 facce, **6 senza punto**; nessuna con due punti; risultato stabile all'arrotondamento.
   * 5 facce sono nate dalle sezioni modificate a mano. B16050 e B16100 tagliano oltre il piede una sponda urbana, il letto di Borgo e il **sottopasso** (un buco); B15900, B15950, B16050 e B16100 incrociano 3–4 breakline invece di 2.
   * La sesta (247.7 m², sponda naturale) è tagliata dalla V02700, che incrocia 3 breakline.
   * Non ho aggiunto punti: va deciso con l'utente se accorciare le sezioni o aggiungere i punti.
6. La B16100 ha 3 vertici.

### Documenti e skill

* **Documenti del progetto:** il documento delle regole è riscritto sullo stato attuale. L'analisi statistica del passo è segnata come da rifare.
* **Skill:**
  * la prima domanda è sui rami: quanti, quale tratto copre ciascuno, nomi e codici;
  * nuovo paragrafo del metodo su come aggiungere, togliere, unire o dividere i rami;
  * nuovo script `snap_near_nodes.py`;
  * spiegazione delle facce senza punto;
  * nuove voci nelle lezioni.

## 24 novembre 2026, pomeriggio: B16250, punti regione mancanti, muri nuovi, eccezione B16100

In QGIS l'utente ha modificato a mano una sezione, ha aggiunto due muri a Borgo (breakline 1462, un anello chiuso in destra, e 1463 in sinistra; la 893 ora passa per i vertici del 1462) e ha tolto il sottopasso di Borgo con le nodestring `link_borgo_monte` e `link_borgo_valle`, per far passare l'acqua in superficie. Le breakline 375 e 891 si sono spostate di meno di 1 mm (snap di QGIS). Ho lavorato a layer chiusi, con gli script della skill.

1. **Sezione modificata.** `sync_cp_bp.py` trova solo la **B16250** (la B16200 coincide già con i suoi bankpoint, `manuale` da prima). I due bankpoint diventano `manuale`, spostati di 1.1 m, e il centerpoint si sposta di 6 mm.
2. **Punti regione: 8 facce senza punto, tutte riempite.** Il punto è messo nel luogo più lontano dai bordi; gli attributi sono quelli della regione da cui la faccia è stata tagliata, cioè del punto che sta nella faccia ottenuta togliendo la sezione che la taglia.
   * 2 facce dentro i muri nuovi 1462 e 1463: `muro`, materiale 11, area massima 2.0 (fid 1051 e 1053).
   * 3 `sponda_antro` (fid 1049, 1055, 1056), 1 `bed_borgo` (1050), tagliate da B16050 e B16100.
   * 1 `sponda_nat` (1052), tagliata dalla V02700.
   * 1 `sottopasso-borgo` (1054), copiato dal punto 30 così com'è: materiale 1, `buco` = 1.
3. Le due scritture insieme, backup `20261124g` (regioni, linea d'asse, centerpoint, bankpoint).
4. **Linee bloccate.** Ricalcolate anche sui punti regione derivati: si aggiungono 1462 e 1463; le linee bloccate prima restano bloccate (34 in tutto, file di lavoro della skill).
5. **Eccezione.** La B16100 con 3 vertici è accettata dall'utente. Nella skill c'è una nuova categoria `exceptions.vertices`, letta da `verify3.py`.
6. Tabella delle sezioni rigenerata (738 righe).

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: le 1476 quote coincidono con il DTM.
2. `check_regions.py`: 918 facce, nessuna senza punto, nessuna con due punti; stabile all'arrotondamento a 1 mm e a 1 cm.
3. `verify3.py`: sezioni, centerpoint e bankpoint `OK`; la B16100 passa come eccezione.
4. `snap_near_nodes.py`: nessuno spostamento possibile. Restano 11 violazioni della regola dei nodi vicini: 7 su linee dei muri (si aggiunge la B16250, con un vertice condiviso con il muro 1463) e le 4 di B06800 e B08900.
5. **Da decidere con l'utente:**
   * punto 30 e nuovo 1054 `sottopasso-borgo`: materiale 1 ma `buco` = 1, quindi restano un buco;
   * punto 61 `pilone-borgo`: senza `buco` ma con materiale 0;
   * la B16450 attraversa la nodestring `edificio_paratoie_borgo`, prolungata a mano a monte;
   * passo ed eccezioni da rimappare; angoli 853/1126 e 1367/B17900.

## 24 novembre 2026, sera: punti buco, nodestring delle paratoie e analisi del passo sui due rami

Decisioni dell'utente sui punti aperti della voce precedente:

1. **`buco` dei punti regione.** Sui punti 30 e 1054 (`sottopasso-borgo`) il campo è stato svuotato: era una dimenticanza, il sottopasso non c'è più. Sul pilone 61 è stato rimesso a 1, perché deve restare un pilone. Fid e posizioni sono invariati. Per farlo `write3.py` della skill ha una chiave nuova, `reg_attr`.
2. **Nodestring `edificio_paratoie_borgo`.** Ora parte dal punto in cui la B16450 incontra il muro 893, quindi la sezione non attraversa più la nodestring. Sono stati tolti i due vertici più a monte aggiunti a mano.
3. Backup `20261124h` (boundary, regioni). Dopo questa scrittura l'utente usa i layer in QGIS: non li tocco più.

### Verifiche (file riletti dal disco)

1. `verify3.py`: nessun incrocio fra sezioni e nodestring; i punti originali con attributi diversi dagli originali sono solo il 30 (materiale 1, voluto).
2. `check_regions.py`: 918 facce, nessuna senza punto, nessuna con due punti; stabile all'arrotondamento.
3. `sync_cp_bp.py`: 0 cambiamenti.

### Analisi statistica del passo, rifatta sui rami V e B

* `scripts/dx_dev.py` e `scripts/dx_dev_fig.py` ora leggono rami, nomi delle sezioni ed eccezioni dalla configurazione; le sezioni con più vertici sono trattate come spezzate. Sui layer di prima dell'unione danno le stesse grandezze di prima per tutte le 732 coppie.
* Risultati (736 coppie: 60 V, 676 B):
  * passo medio 50.07 m, deviazione standard 0.74 m;
  * dx_dev_abs dell'intero modello 0.183: il passo più corto è B02250–B02300 (40.90 m, angolo 83°), seguito da B27350–B27400 (41.86 m). Senza queste due coppie scende a 0.086;
  * B02250–B02300 e B02100–B02150 sono nate dallo spostamento delle vecchie N verso monte: sono finite in una curva di quasi 90°.
* Documento [Brenta_analisi_passo_50m.md](Brenta_analisi_passo_50m.md) riscritto sullo stato attuale; CSV e figure rigenerati.

## 24 novembre 2026, notte: ultime sezioni modificate a mano ed eccezioni accettate

L'utente ha controllato tutte le violazioni, ha modificato a mano B00150, B01150, B01900 e B02000 e ha tolto le nodestring `check_portata_1` e `check_portata_2` (ora le nodestring sono 48). Tutto quello che resta è accettato come eccezione. Ho scritto solo nei layer chiusi; boundary era ancora aperto in QGIS ed è stato solo letto.

1. **Bankpoint e centerpoint.** `sync_cp_bp.py` trova le 4 sezioni: 4 bankpoint diventano `manuale` (spostati di 2.1–2.5 m) e i centerpoint si spostano di 2–24 mm.
2. **Vertici a pochi millimetri dagli incroci.** Le sezioni modificate incrociano le breakline a 2–27 mm da un vertice (B01150: linee 38, 39, 40, 41; B01900: linea 187). `fix_manual.py` porta quei vertici sull'incrocio, così non nascono lati di mesh di pochi millimetri.
3. **Punti regione.** Togliendo `check_portata_1` e `check_portata_2` si sono fuse delle facce: 6 facce con 3 punti originali e 2 con 2 punti derivati, tutti con gli stessi attributi. In ogni faccia si tiene il punto con il fid più basso; sono tolti gli originali 66, 67, 73, 74, 75, 76, 77, 78, 87, 88, 91, 92 e i derivati 997, 1003. I punti regione sono ora 904.
4. Tutto in una scrittura, backup `20261124i` (breaklines, regioni, linee d'asse, centerpoint, bankpoint).
5. **Configurazione** (`docs/rcs_config_brenta_vb.json`): `nodestrings.count` = 48; gli originali tolti sono in `originals.region_fids_deleted`; tutte le eccezioni sono registrate con il motivo (elenco in [regole e metodo](Brenta_regole_e_metodo.md), §14 bis).

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: le 1476 quote coincidono con il DTM. `fix_manual.py`: nulla da correggere.
2. `check_regions.py`: 904 facce, nessuna senza punto, nessuna con due punti; stabile all'arrotondamento.
3. `verify3.py`: passo, regola dei nodi vicini (anche sui muri) e angoli coincidono esattamente con le eccezioni. Restano segnalati, ma non sono violazioni: il fid 22 della V00000, gli attributi del punto 30 voluti dall'utente e il punto 1016 a 0.52 m da una linea.
4. Tabella delle sezioni rigenerata.

### Analisi del passo

Rifatta con le eccezioni: 25 coppie escluse. Senza eccezioni dx_dev_abs dell'intero modello vale 0.085: il passo minimo è B18750–B18800 (45.82 m) e il dt CFL è il 91.5% di quello con il passo medio. Con tutte le coppie restano 0.183 e B02250–B02300 (40.90 m). Documento, CSV e figure aggiornati.

## 26 novembre 2026: B13100 allargata a destra e B06800 sistemata

L'utente ha allargato a mano verso destra la B13100 e, in QGIS, ha spostato i vertici 562 e 565 (con le breakline 834 e 836) vicini alla B06800.

1. **Bankpoint e centerpoint.** `sync_cp_bp.py` trova solo la B13100: il bankpoint destro diventa `manuale` (spostato di 2.37 m) e il centerpoint si sposta di 3 cm. Backup `20261126a` (linee d'asse, centerpoint, bankpoint). Gli altri layer non sono stati scritti.
2. **Eccezione scaduta.** La B06800 non viola più la regola dei nodi vicini; la sua eccezione è tolta dalla configurazione. Resta B08900.

### Verifiche (file riletti dal disco, dopo la chiusura di QGIS)

1. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: le 1476 quote coincidono con il DTM. `fix_manual.py`: nulla da correggere.
2. `snap_near_nodes.py`: nessuno spostamento, nessun rifiuto.
3. `check_regions.py`: 904 facce, nessuna senza punto, nessuna con due punti.
4. `verify3.py`: passo, nodi vicini e angoli coincidono con le eccezioni. Restano i soli avvisi noti (fid 22 della V00000, attributi del punto 30, punto 1016 a 0.52 m da una linea).
5. Tabella delle sezioni e analisi del passo rigenerate: 23 coppie escluse; senza eccezioni dx_dev_abs 0.085 (B18750–B18800), con tutte le coppie 0.183 (B02250–B02300).

I layer sono definitivi per rigenerare la mesh.

## 26 novembre 2026, seconda modifica: B16850 allargata

L'utente ha allargato a mano la B16850 e ha ritoccato le breakline 896, 920 e 921.

1. **Bankpoint e centerpoint.** `sync_cp_bp.py` trova solo la B16850. I due bankpoint diventano `manuale`, spostati di 2.81 m a sinistra e di 5.90 m a destra, e il centerpoint si sposta di 12 cm. Backup `20261126b` (linee d'asse, centerpoint, bankpoint).
2. **Verifiche** (file riletti dal disco):
   * `sync_cp_bp.py`: 0 cambiamenti; le quote coincidono con il DTM;
   * `snap_near_nodes.py` e `fix_manual.py`: nulla da correggere;
   * 904 facce, una per punto;
   * nessun angolo nuovo sotto i 30°;
   * nodi vicini come le eccezioni.
   * **Nuovo:** B16850–B16900 è 50.62 m lungo la linea d'asse, fuori tolleranza. Non è un'eccezione registrata: da decidere con l'utente.
3. Tabella delle sezioni e analisi del passo rigenerate; i valori di sintesi non cambiano (dx_dev_abs 0.183 con tutte le coppie, 0.085 senza eccezioni).

## 26 novembre 2026: eccezione B16850–B16900

L'utente accetta come eccezione di passo la coppia B16850–B16900 (50.62 m lungo la linea d'asse, B16850 allargata a mano). È registrata in `docs/rcs_config_brenta_vb.json` e nel §14 bis delle regole. `verify3.py`: il passo coincide di nuovo esattamente con le eccezioni. Analisi del passo rifatta: 24 coppie escluse, dx_dev_abs senza eccezioni 0.085 (B18750–B18800), con tutte le coppie 0.183. Nessun layer scritto.

## 1 dicembre 2026: sezioni di Borgo modificate a mano e muri suddivisi

L'utente ha modificato a mano le sezioni di Borgo da B16150 a B16650 e la nodestring `idrometro_Borgo`, e ha ritoccato le breakline 894, 895, 910. Le sezioni ora attraversano le strisce dei muri e le dividono in pezzi.

1. **Riparazioni** (`fix_manual.py`): z = m = 0 sulle sezioni B16150 e B16250; un vertice della breakline 894 a 0.2 mm dall'incrocio con la B16550 portato sull'incrocio.
2. **Bankpoint e centerpoint** (`sync_cp_bp.py`): 8 centerpoint spostati di pochi millimetri; 12 bankpoint diventano `manuale` (B16150–B16600; la B16550 non è più `nodestring`).
3. **Punti regione:** 13 facce senza punto, riconosciute togliendo le sezioni di Borgo e `idrometro_Borgo` dal grafo:
   * 12 pezzi delle strisce dei muri: `muro`, materiale 11, area massima 2.0 (fid 1057–1059, 1061–1069);
   * 1 faccia di 149 m² vicino alla B16550: `sponda_antro`, materiale 2, area massima 2.0 (fid 1060).
4. Tutto in una scrittura, backup `20261201a`. Linee dei muri bloccate ricalcolate (le precedenti restano bloccate).

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti; le quote coincidono con il DTM.
2. Regola dei nodi vicini e angoli: coincidono con le eccezioni. L'eccezione di passo B16300–B16350 non serve più.
3. **Da sistemare prima della mesh:** `idrometro_Borgo` e la B16550 non coincidono più. La nodestring finisce sulla sezione, mentre la sezione comincia a 1.1 mm dalla nodestring: fra le due restano 2 facce di area quasi nulla, senza punto. Va deciso con l'utente come farle coincidere.

## 1 dicembre 2026, pomeriggio: idrometro di Borgo sistemato dall'utente, analisi del passo

L'utente ha sistemato a mano `idrometro_Borgo` e la B16550: ora la nodestring sta tutta sulla sezione (i suoi due vertici sono sulla sezione, angolo 0°), e la B16550 si allunga di 1.25 m a sinistra fino al muro esterno. Le due facce sottilissime fra le due linee sono sparite.

1. **Bankpoint:** `B16550_sx` spostato di 1.25 m (`manuale`). Backup `20261201b` (linee d'asse, centerpoint, bankpoint).
2. **`verify3.py` della skill:** una nodestring posata su una sezione (tutti i vertici sulla sezione) è ora classificata come `nodestring on section`, non come incrocio.
3. **Eccezione scaduta:** B16300–B16350 è di nuovo nel passo; tolta dalla configurazione.

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti; le quote coincidono con il DTM; `fix_manual.py` e `snap_near_nodes.py`: nulla da correggere.
2. `check_regions.py`: 917 facce, nessuna senza punto, nessuna con due punti, nessuna faccia sottile.
3. `verify3.py`: nessun incrocio fra sezioni e nodestring; passo, nodi vicini e angoli coincidono con le eccezioni. Restano i soli avvisi noti.
4. Tabella delle sezioni e analisi del passo rigenerate: 23 coppie escluse; dx_dev_abs 0.183 con tutte le coppie (B02250–B02300), 0.085 senza eccezioni (B18750–B18800).

I layer sono pronti per la mesh.

## 14 dicembre 2026: un solo backup dei layer

Su richiesta dell'utente, per ridurre la confusione:

1. **Backup dello stato attuale** con tag `20261214`: `bankpoints_50m`, `boundary_50m`, `breaklines_50m`, `centerline_50m`, `centerpoints_50m`, `regioni_ponti_50m`, `punti_quote_fisse`, `quote_fisse`. Ogni copia ha lo stesso SHA-256 dell'originale e `PRAGMA integrity_check` = ok. Nessun file `-wal` presente al momento della copia.
2. **Backup precedenti cancellati:** 67 file `*_backup_*.gpkg`, dal 17 novembre al 1° dicembre 2026. Erano tutti nella storia di git, da cui si possono recuperare. I tag citati nelle voci precedenti di questo registro si riferiscono a quei file.

## 14 dicembre 2026: sezioni di Borgo ogni 20 m

Richiesta dell'utente: a Borgo il numero di Froude cambia spesso e il modello 1D, con sezioni ogni 50 m, non riproduce il 2D. Fra la B16150 e la B16750 le sezioni vanno messe ogni **20 ± 0.2 m**, con nomi B16150, B16170, B16190, …, e deve restare una sezione sull'idrometro di Borgo. Nuovo script [`scripts/borgo20.py`](scripts/borgo20.md).

1. **Sezioni fisse:** B16150, **B16550** (contiene `idrometro_Borgo`) e B16750. Fra B16150 e B16550 ci sono 20 intervalli di 20.146 m; fra B16550 e B16750 ci sono 10 intervalli di 20.181 m. L'idrometro resta quindi sulla B16550.
2. **Stazioni saltate (3):**
   * **B16230** (s 16333.36): cade 0.9 m a valle dell'impalcato del Ponte Bordignon (s 16328.0–16332.5), dentro la zona `keep_clear` (da 5 m a monte a 20 m a valle del ponte). Con un passo di 20 ± 0.2 m e la B16150 fissa, quella stazione cade comunque fra 16332.5 e 16333.6.
   * **B16450 e B16470** (s 16554.96 e 16575.11): attraverserebbero le pile dell'edificio delle paratoie (punti 61 e 62, `buco` = 1, s 16552–16589). Una sezione non può attraversare un buco della mesh.

   Ne risultano due intervalli lunghi: B16210–B16250 (40.29 m) e B16430–B16490 (60.44 m).
3. **Estremi delle sezioni:** seguono la regola delle sezioni di Borgo disegnate a mano dall'utente, controllata sulle vecchie: la sezione attraversa il muro e finisce sulla sua linea esterna, oppure finisce sulla nodestring dell'edificio. Dove non ci sono né muri né edifici, l'estremo è interpolato fra le sezioni disegnate a mano. Il metodo automatico della skill (`next_bed`, `obst`, `bank`), provato sulle vecchie stazioni, si fermava 0.5 m prima dei muri e, a valle della B16650, dava sezioni larghe fino a 16 m dove l'utente le aveva ridotte a 10 m. Per questo non è stato usato. Risultato: 23 estremi `muro`, 11 `nodestring`, 16 `manuale` (`regola` `interp_borgo20`).
4. **Punti regione:** 7 tolti (975 e sei pezzi di muro, 1058–1068) e 39 nuovi (`muro`, `bed_borgo`, `sponda_antro`, `bed`), solo nelle facce toccate dalle sezioni. Il suggerimento di `regions2` di togliere il punto 49 (`bed`) non dipende da questo lavoro ed è stato lasciato stare.
5. **Scrittura:**
   * il primo tentativo (backup `20261214b`) aveva tolto per errore anche la B16550: i 5 layer sono stati ricopiati dal backup, verificati byte per byte, e lo script corretto;
   * scrittura buona con backup `20261214c` (sezioni, punti regione, linee d'asse, centerpoint, bankpoint);
   * poi `snap_near_nodes.py` ha spostato 3 vertici sugli incroci, sulle breakline 894 (B16510, 0.15 m) e 895 (B16630, 1.10 m; B16650, 0.09 m): backup `20261214d`.
   * Il backup `20261214b` è lo stato prima di questo passo.
6. **Skill:** nuova chiave `sections.zones` nella configurazione, con passo, tolleranza e nomi propri per un tratto di ramo. `common.py` ha i nuovi metodi `zones`, `spacing_of`, `name_step` e `section_number`. `verify3.py` controlla passo e nomi per zona; un salto di nome è ammesso solo per una coppia elencata in `exceptions.spacing`. Configurazione del progetto: zona B 16150–16750, 20 ± 0.2 m.
7. **Tabella delle sezioni** rigenerata: 753 righe.

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: 1506 bankpoint, tutte le quote uguali alla cella del DTM.
2. `check_regions.py`: 949 facce; nessuna senza punto e nessuna con due punti.
3. `check_angles.py`: nessun angolo nuovo sotto i 30°.
4. `verify3.py`: nessun incrocio fra sezioni e fra sezioni e nodestring. Le sezioni che finiscono sugli edifici risultano come `section end on nodestring`. Restano da approvare (**in attesa dell'utente**):
   * **passo e nomi:** coppie B16210–B16250 e B16430–B16490 (stazioni saltate);
   * **nodi vicini su linee bloccate dei muri:** B16190 (2 incroci), B16250, B16290, B16310, B16330 (2), B16390, B16430, B16570, B16590, B16650, B16670, da 0.47 a 1.94 m. Undici sono incroci interni con la linea al piede del muro, quindi non si risolvono spostando l'estremo della sezione.
   * **eccezioni scadute**, perché le sezioni non esistono più: passo B16400–B16450, B16450–B16500, B16600–B16650; nodi vicini B16450, B16600. Le eccezioni B16250 e B16650 si riferivano alle vecchie geometrie.
5. Analisi del passo (`dx_dev`) **non** aggiornata: va adattata al passo misto e attende il via dell'utente.

## 14 dicembre 2026, sera: Borgo completata dopo le modifiche dell'utente

Indicazioni dell'utente:
* mettere la sezione del ponte dove cade, purché non finisca nel buco;
* B16390, B16410 e B16430 modificate a mano;
* B16450 aggiunta a mano;
* mettere la B16470 anche se attraversa le pile;
* intervalli fuori tolleranza accettati;
* analisi statistica da non aggiornare per ora.

1. **B16230 e B16470** calcolate con `borgo20.py` (nuove opzioni `only`, `allow_clear`, `allow_hole`):
   * B16230 (s 16333.36): fra i muri 1463 e 1462, a 0.50 m da `Ponte_Bordignon_valle`; non tocca l'impalcato.
   * B16470 (s 16575.11): attraversa le due pile e va dal muro 1070 a `edificio_paratoie_borgo`. La regola degli estremi prima scambiava la pila per un muro; ora i buchi vengono attraversati.
2. **Inserimento** (`borgo20.py insert`): la B16450 dell'utente (fid 816, id vuoto) e le due nuove sono state messe in ordine di progressiva. La B16450 ha centro all'incrocio con la linea d'asse (s 16553.52); i suoi bankpoint: sx `manuale` (11.20 m), dx `nodestring` `edificio_paratoie_borgo` (10.99 m).
3. **Punti regione:**
   * tolti 1051 e 1053 (`muro`), aggiunti 13: `bed_borgo`, `muro`, `pilone-borgo` con `buco` = 1 nei due pezzi di pila tagliati dalla B16470;
   * due pezzi di muro sotto il ponte, tagliati dalla B16230 (1.2 e 36.4 m²), non erano stati riempiti da `regions2`: punti `muro` (materiale 11, area massima 2.0) messi a mano nel punto più interno della faccia.
   * Fra B16390 e B16430 nessuna faccia di muro è rimasta senza punto.

   Scrittura con backup `20261214e`.
4. **Sezioni modificate a mano** (`sync_cp_bp.py`): centerpoint di B16390 (−0.18 m) e B16430 (+0.40 m); bankpoint B16390 sx e dx, B16410 dx e B16430 dx diventano `manuale`. Backup `20261214f`.
5. **B16430:** l'estremo sinistro sporgeva di 0.5 mm oltre `edificio_borgo_sx_2` e la breakline 915 (incrocio vero per `verify3`). Il vertice è stato riportato sull'incrocio, backup `20261214g`; poi il bankpoint è stato riallineato, backup `20261214h`.

### Verifiche (file riletti dal disco)

1. `sync_cp_bp.py`: 0 cambiamenti. `verify3_dtm.py`: 1512 bankpoint, quote uguali al DTM.
2. `check_regions.py`: 960 facce; nessuna senza punto e nessuna con due punti. Con le coordinate arrotondate a 10 mm compare una faccia di 0.001 m² dove la B16450 passa per un vertice del contorno di una pila (breakline 1073); nessun punto cambia faccia.
3. `check_angles.py`: nessun angolo nuovo sotto i 30°. `verify3.py`: nessun incrocio vero fra sezioni e nodestring.
4. **In attesa dell'utente (eccezioni):**
   * **vertici:** B16390 e B16430 hanno 3 vertici (disegnate così);
   * **passo:** B16390–B16410 (20.33 m), B16410–B16430 (20.55), B16430–B16450 (18.30), B16450–B16470 (21.59);
   * **nodi vicini, linee dei muri bloccate:** B16190 (2), B16230 (3: 0.50, 0.50, 1.25 m), B16250, B16290, B16310, B16330 (2), B16390, B16430, B16450, B16570, B16590, B16650, B16670;
   * **nodi vicini, altri:**
     * B16390: vertice della breakline 914 a 0.77 m, che è anche vertice di una nodestring;
     * B16470: due vertici del contorno della pila 1073 (1.28 e 1.73 m), non spostabili per i punti regione vicini;
   * **scadute:** passo B16400–B16450, B16450–B16500, B16600–B16650; nodi vicini B16600. B16450 resta, con la nuova geometria.
5. Tabella delle sezioni rigenerata: 756 righe. Analisi statistica non aggiornata, come richiesto.

## 14 dicembre 2026, sera: eccezioni di Borgo registrate, backup `c` cancellati

Con il consenso dell'utente:

1. **Eccezioni registrate** in `docs/rcs_config_brenta_vb.json`, tabella in §14 bis delle regole:
   * vertici: B16390, B16430;
   * passo: B16390–B16410, B16410–B16430, B16430–B16450, B16450–B16470;
   * nodi vicini su linee bloccate dei muri: B16190, B16230, B16250, B16290, B16310, B16330, B16390, B16430, B16450, B16570, B16590, B16650, B16670 (resta B15950);
   * altri nodi vicini: B16390 (breakline 914), B16470 (contorno della pila 1073).
2. **Eccezioni scadute tolte:** passo B16400–B16450, B16450–B16500, B16600–B16650; nodi vicini B16600.
3. **Backup cancellati:** i 5 file `*_backup_20261214c.gpkg`, identici ai `20261214b`.
4. `verify3.py`: restano solo gli avvisi noti, cioè fid 22 della V00000, attributi del punto 30, combinazioni di attributi e punti originali 41 e 47.

## 14 dicembre 2026, sera: B16470 modificata dall'utente

1. **B16470** (modificata a mano): centerpoint spostato di 0.30 m; bankpoint sx (9.66 m) e dx (15.84 m) diventano `manuale`. Backup `20261214i`. La sezione aveva z diversa da 0: `fix_manual.py` l'ha azzerata, backup `20261214j`.
2. **Eccezioni:**
   * nuova coppia di passo B16470–B16490 (19.78 m in linea retta); aggiornata la B16450–B16470 (21.89 m);
   * la B16390 era sia fra i nodi vicini sia fra le linee dei muri. `verify3` esclude tutti gli incroci di una sezione già presente fra i nodi vicini, quindi ora la B16390 resta solo lì, con un motivo che comprende anche il vertice del muro 893 a 1.08 m.
3. **Punti regione del muro a destra di B16390, B16410, B16430** (segnalati mancanti dall'utente): nei layer derivati e negli originali non c'è nessuna linea oltre la breakline 893 in quel tratto. Le estremità destre delle tre sezioni (da 1.3 a 1.8 m oltre la 893) finiscono dentro la faccia `sponda_antro` (punto 85, 21 455 m²). `check_regions` non trova facce senza punto. Si chiede all'utente quale muro intende.
4. Verifiche: `sync_cp_bp` 0 cambiamenti, `verify3_dtm` OK, `check_regions` OK, `check_angles` OK, `verify3` solo avvisi noti. Tabella delle sezioni rigenerata.

## 14 dicembre 2026, sera: muro delimitato da `quote_fisse`, convenzioni dei bankpoint

1. **Il muro a destra di B16390–B16430** è delimitato dall'anello 29 di `quote_fisse`, non da breakline (indicazione dell'utente). Le tre sezioni lo dividono in due facce, di 30.2 e 30.5 m²: punti `muro` (materiale 11, area massima 2.0) al centro del cerchio inscritto, fid 1122 e 1123, backup `20261214k`. Mancavano anche prima di oggi.
2. **Skill:** nuova chiave `extra_lines` nella configurazione, con le linee che BASEmesh riceve oltre a breakline e nodestring. `common.extra_lines()` le legge; le usano `graph.py --layers out`, `regions2.py`, `check_regions.py` e `verify3.py`. Configurazione del progetto: `quote_fisse` limitato agli anelli 29 e 32, perché gli altri coincidono con le breakline entro 1 mm e con loro il grafo mostrava 20 schegge sotto il millimetro e un falso accorpamento di facce (punti 86 e 1065).
3. **Anello 32** (sotto il Ponte Bordignon): corre per circa 20 m a pochi centimetri dal muro e lascia 3 facce senza punto (0.9 m² larghe al massimo 9 cm, e due quasi nulle). C'erano già prima; `quote_fisse` è originale e non è stato toccato. **Da decidere con l'utente.**
4. **Convenzioni dei bankpoint** (`verify3` riga 9, che prima non avevo letto per intero: errore mio): 48 bankpoint di Borgo riportati alle convenzioni:
   * `muro` con `regola` `muro` (25);
   * estremi a metà della facciata di un edificio da `nodestring` a `muro`/`muro` (10);
   * `manuale` con `regola` `manuale` (13).

   Backup `20261214l`. `borgo20.py` ora produce direttamente queste convenzioni.
5. **`verify3.py`:** corretto un errore mio nella riga che costruisce il grafo (un commento troncava l'istruzione).
6. **Verifiche:** `sync_cp_bp` 0 cambiamenti, `verify3_dtm` OK, `check_angles` OK. `verify3` dà solo avvisi spiegati:
   * riga 3: fid 22 della V00000;
   * riga 21: le 3 facce dell'anello 32;
   * righe 22 e 23: noti;
   * riga 24: punti `muro` a meno di 1 m da una linea nelle strisce di muro strette;
   * `check_regions` riga 5: un punto con `buco` in più, perché la pila tagliata dalla B16470 ha due pezzi.

## 23 dicembre 2026: sezioni sui ponti, Ponte Bordignon, tolleranza a mezzo passo

Richiesta dell'utente, con le risposte ai dubbi:
* ponti: la sezione sta sulla linea di monte, con la larghezza solita;
* tolleranza a mezzo passo su tutto;
* B16390, B16410 e B16430 non si toccano (l'allargamento a destra e il raddrizzamento della B16430 sono stati annullati dall'utente);
* la B16470 è una sezione in tre parti.

1. **Backup di partenza** `*_backup_20261223.gpkg` (8 layer, SHA-256 verificati).
2. **Configurazione** (`docs/rcs_config_brenta_vb.json`):
   * passo 50 ± 25 m (`sections.tol`), zona B16150–B16750 20 ± 10 m;
   * `sections.composite` = B16470 → `B16470_1`, `_2`, `_3`;
   * tolta la zona `keep_clear` del Ponte Bordignon.
3. **Skill:**
   * `common.composite()` e `common.merge_composite()`, usate da `verify3.py`, `sync_cp_bp.py` e `sections_csv.py`;
   * `locked_lines.py --derived` aggiunge `extra_lines` al grafo; senza, l'anello 29 faceva sembrare un muro la `sponda_antro` e bloccava a torto le breakline 949, 853 e 894–896.
4. **[`ponti23.py`](scripts/ponti23.md)**, backup `20261223a`. Ogni sezione spostata mantiene il nome:

   | Sezione | Spostata su |
   |---|---|
   | B03850 | `P13_monte_idrometro_Ponte_Cervia` |
   | B07050 | `P17_monte` |
   | B09850 | `P20_monte` |
   | B11500 | `P27_monte` |
   | B33150 | `Ponte_Filippini_monte` |
   | B16230 | Ponte Bordignon, 4 vertici fra i lati esterni e interni dei muretti |

   * Le larghezze ai ponti calano (per esempio B11500 da 29.8 a 17.1 m), perché i bankpoint sono calcolati sulla linea del ponte.
   * Tutti i passi rientrano nelle tolleranze: il più lungo è 71.08 m (B33150–B33200), il più corto nella zona a 20 m è 12.30 m (B16210–B16230).
   * Punti regione: tolti 311, 414, 971, 991, 1013, 1109, 1113, 1120, 1121 e i doppioni delle pile 1117 e 1119; nuovi 1124 (`bed_borgo`) e 1125 (`muro`).
5. **Vertici in comune** (`ponti23.py vtx`), backup `20261223b`. Gli estremi delle sezioni dei ponti stavano a circa 1e-10 m dalle nodestring di monte e dalle breakline sottostanti (1421, 1113, 1115, 1117, 1417), e il grafo aveva facce di area nulla. Ora sono vertici di tutte e tre le linee; la geometria non cambia.
6. **Eccezioni:**
   * aggiunta la B16230 fra le sezioni con più vertici (4, indicazione dell'utente);
   * tolta la B16230 dalle linee bloccate dei muri e la B16470 dai nodi vicini, perché non servono più;
   * tolte tutte le 18 eccezioni di passo, che rientrano nelle nuove tolleranze. Le coppie erano:
     * V00000–V00050, V01050–V01100;
     * B01150–B01200, B01900–B01950, B02000–B02050, B02100–B02150, B02250–B02300;
     * B15900–B15950, B15950–B16000, B16050–B16100;
     * B16390–B16410, B16410–B16430, B16430–B16450, B16450–B16470, B16470–B16490;
     * B16850–B16900, B17050–B17100, B27350–B27400.
7. **Sezioni invariate**, controllate sul backup di partenza: tutte tranne le sei sopra. In particolare non sono cambiate:
   * B16150, quindi la zona a 20 m resta B16150–B16750;
   * B16000, B16050, B16100;
   * B16470_1..3;
   * B16550 (idrometro di Borgo);
   * V03000 e tutto il tratto V/B fra la divergenza e la confluenza.
8. **Verifiche:** `sync_cp_bp` 0 cambiamenti; `fix_manual` 0 facce senza punto; `snap_near_nodes` 0; `check_angles` OK; `verify3_dtm` OK. `verify3` dà solo avvisi noti:
   * riga 3: fid 22 della V00000 e id nulli di `B16470_1..3`;
   * riga 21: 2 facce dell'anello 32 (erano 3);
   * righe 22–24.

   Tabella delle sezioni rigenerata: la B16470 ora misura 21.51 m (somma delle parti, senza le pile) invece di 25.5 m.
9. **Da fare:** rigenerare la mesh. L'analisi statistica del passo aspetta il via dell'utente.
