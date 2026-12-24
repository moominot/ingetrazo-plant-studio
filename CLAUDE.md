# Plant Studio per a IngeTrazo

Extensió que genera plantes de jardí lleugeres (mates, arbusts, després gramínies i arbres) amb un pressupost de triangles, perquè se'n puguin plantar centenars. El paquet és `plant_studio/`.

## Com treballar amb l'usuari

- Escriu en **català**; respon sempre en català.
- Sovint no és davant l'ordinador: **ensenya captures** del que fas i digues si són de dins o de fora del programa.
- Digues clarament què **no** has comprovat.
- **No treguis botons ni funcions sense consultar-ho.**
- Commit, push, versions i *pull requests*: només quan ho demani.
- El repositori és **públic**: cap dada personal, nom de client, camí de l'ordinador ni model real de l'usuari.

## Abans de tocar la interfície

Llegeix la guia d'estil de les extensions: `guia-estil-extensions/GUIA.md` (còpia a `docs/estil/` de [ingetrazo-render-studio](https://github.com/moominot/ingetrazo-render-studio)). Tauler de 240 px, targetes, mode expert, un registre únic de paràmetres.

## Disseny

- **Un motor per família de plantes**, molts presets per motor; el tipus és `plant.mode` (0 mata `engine.py`, 1 enfiladissa `climber.py`, 2 cactus `cactus.py`, 3 arbre `tree.py`) i cada ajustament diu a quins tipus s'aplica (`Param.engine`). Falten gramínies i aromàtiques.
- **Enfiladissa**: l'eina `CoverTool` (tool.py) dibuixa un rectangle o una silueta sobre la cara/pla clicat; el motor cobreix el contorn amb sarments i fulles dins `budget.triangles`; el component porta la matriu del pla.
- **Cada ajustament es descriu una sola vegada** a `params.py` (clau, grup, tipus, límits, valor per defecte, si surt a la vista simple). La pestanya Expert, l'ull, el restabliment i el desat en sortiran. Només es guarda el que no té el valor per defecte.
- **Un preset és un fitxer JSON** (`presets.py`): format `plant-studio-preset`, versió, nom (amb `names` per a ca/es) i els valors que difereixen del per defecte. Els integrats són a `plant_studio/presets/`; exportar és escriure'l, importar és llegir-lo.
- **Determinista**: mateixos valors i mateixa variant (`shape.seed`) donen la mateixa planta.
- **Una planta és un component** (`xform` no nul): les còpies comparteixen malla. Comprovat: 200 còpies → 1 malla al GLB i a Blender, i el viewport les dibuixa en uns 6 ms. Variar un parterre vol dir generar unes quantes variants i repartir-les, no una per còpia.
- **Colors = materials amb nom** (`engine.build(..., materials=scene.materials)`): «<planta> - leaves» (3 tons: dark/mitjà/light), «- stems», «- flowers». El sufix `leaves` és el que fa que Render Studio detecti les fulles com a **Foliage** (translucidesa) pel nom; la detecció (`materials.py` de Render Studio, `_DETECT`) només accepta plurals i col·lectius (fulles, hojas, leaves, foliage…), mai «leaf/fulla/hoja» sols (hi ha la «hoja de puerta»). Si es canvia el sufix, cal canviar la detecció.
- Pressupost: tiges i flors primer, les fulles omplen la resta (`budget.triangles`); a les enfiladisses, si fulles i flors no hi caben, es redueixen en la mateixa proporció, i els sarments es reparteixen per tota la silueta.
- Textos de la interfície en anglès al codi, amb català i castellà a `texts.py` i 18 idiomes més a `locale/*.json` (també els noms dels predefinits). Tot text nou va als 20 idiomes; una prova ho comprova.
- Les plantes són esquemàtiques i no pretenen ser fidels a la realitat: es diu a l'ajuda, al README i a la descripció del catàleg.
- Mòduls purs (`params`, `presets`) sense Qt ni IngeTrazo; el motor importa `core` quan construeix.

## Pendent

- **Panell fet (0.2.0)**: `panel.py` (presets, vista simple, mode expert, Plantar, Desa, Importa), `ui.py`/`wheel_guard.py`/`header_tools.py` copiats de la guia, `icons.py`, `texts.py`. Falta de la guia: l'**ull** per fila, el **cercador**, les disposicions desades i el «+» de la targeta; ara el mode expert mostra tots els ajustaments sense més.
- **Mai vist dins d'IngeTrazo**: les captures (`tools/shots.py`) són fora de pantalla; la capçalera de la safata, el tema real i el diàleg de color no s'han provat. Instal·lar només amb el vistiplau.
- **Galeria feta (0.3)**: targeta Galeria amb categories (Mates, Enfiladisses, Cactus, Arbres, A mida) i botó **Aleatori** (`params.randomize`: variant nova i ±25 % als ajustaments amb `Param.vary`, sempre des de la planta triada, sense derivar). **A mida** = qualsevol motor des dels seus valors per defecte (targeta Tipus). Falten: miniatures als botons de preset, i grups dins de cada categoria (la de mates ja té 15 botons).
- **Vist només fora del programa** (`tools/contact.py`, plantilla de contacte): les capçades dels arbres són encara massa tuf-tuf (branques llargues, fulles soltes); afinar. Cap tipus nou provat dins d'IngeTrazo.
- **Plantar** fa clic on es vol i mostra abans del clic la silueta (cercle a terra + cúpula, `tool.outline`); falta escampar (parterres) amb variants, i editar al lloc una planta ja plantada.
- Segon motor: gramínies i aromàtiques; arbres amb tronc al final.
- **Bloqueig**: les aturades de 40 s en afegir plantes són de la safata d'IngeTrazo (`views/tray.py`, `_do_layout`/`heightForWidth`, en refer la llista de materials), no de l'extensió ni del viewport; vist al `gc_tune.log`. Pendent al nucli.
- **Viewport**: amb `back` les mates es veuen molt fosques (al render no). Sense diagnosticar.
- Verificar al render que les instàncies conserven color i `back`.
- Exportació a la biblioteca de components i a GLB/OBJ.

## Proves

Des de la carpeta del repositori:

```bash
INGETRAZO_SRC=<codi d'IngeTrazo> QT_QPA_PLATFORM=offscreen python -m pytest tests
```

Sense `INGETRAZO_SRC` es salten les del motor; les de paràmetres i presets són Python pur.

## Avaluat dins d'IngeTrazo (2026-12-02, pont)

- **Les vores de les cares es dibuixen damunt de cada triangle**: milers de fulles petites es veien negres/blau marí al viewport. Les vores del fullatge, de les flors, de tiges i branques i del cactus s'amaguen (`edge.hidden`, `engine.hide_outline`); el tronc dels arbres també. Els colors reals surten quan no hi ha vores.
- `attrs["back"]=True` no és el culpable (era la hipòtesi antiga).
- Les fulles dels predefinits mediterranis eren massa petites (semblaven branques nues): ara ×2,2.
- Falta: cactus columnar i figuera de moro encara esquemàtics; base de l'olivera massa quadrada; peu del pi.
- Per provar sense reiniciar el programa: carregar el paquet des del repo amb `importlib` sota un altre nom (`ps_eval`) dins `run_python` del pont; el programa en marxa té els mòduls antics a memòria.
- **Render amb Blender (Cycles, Render Studio, 2026-12-02)**: planta d'un de cada tipus renderitzada; els colors i les ombres surten bé i el fullatge es veu com a fullatge. Per a repetir-ho des del pont: localitzar el `StudioPanel` amb `QApplication.allWidgets()` i cridar `panel.render(save_to=ruta)`. **No s'han provat còpies/instàncies al render.** Mal: l'estrelítzia gegant surt com un manat de tiges amb poques fulles; la figuera de moro és una cadena prima; el cactus columnar es veu facetat.
- **Arreglat (2026-12-02, vist al render de Blender)**: estrelítzies = `cactus.kind` 4 (petiols llargs + pales ovals; ara són del tipus Cactus/suculenta, mode 2); figuera de moro més frondosa i gruixuda; cactus amb vores toves (`edge.soft`, el render arrodoneix la superfície); tronc del pi més gruixut; olivera i ullastre amb fulles més grans. **Còpies comprovades**: 15 grups → 11 malles (les còpies comparteixen malla) i al render conserven color. Un render amb 15 plantes triga ~10 s (Cycles, 1920×1000).
- Pendent: la figuera de moro encara pareix un manat de globus; veure-la de prop.
