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

- **Un motor per família de plantes**, molts presets per motor. Ara només n'hi ha un: la mata rodona (`engine.py`). Les gramínies i les aromàtiques necessiten el seu propi.
- **Cada ajustament es descriu una sola vegada** a `params.py` (clau, grup, tipus, límits, valor per defecte, si surt a la vista simple). La pestanya Expert, l'ull, el restabliment i el desat en sortiran. Només es guarda el que no té el valor per defecte.
- **Un preset és un fitxer JSON** (`presets.py`): format `plant-studio-preset`, versió, nom (amb `names` per a ca/es) i els valors que difereixen del per defecte. Els integrats són a `plant_studio/presets/`; exportar és escriure'l, importar és llegir-lo.
- **Determinista**: mateixos valors i mateixa variant (`shape.seed`) donen la mateixa planta.
- **Una planta és un component** (`xform` no nul): les còpies comparteixen malla. Comprovat: 200 còpies → 1 malla al GLB i a Blender, i el viewport les dibuixa en uns 6 ms. Variar un parterre vol dir generar unes quantes variants i repartir-les, no una per còpia.
- **Colors = materials amb nom** (`engine.build(..., materials=scene.materials)`): «<planta> - leaves» (3 tons: dark/mitjà/light), «- stems», «- flowers». El sufix `leaves` és el que fa que Render Studio detecti les fulles com a **Foliage** (translucidesa) pel nom; la detecció (`materials.py` de Render Studio, `_DETECT`) només accepta plurals i col·lectius (fulles, hojas, leaves, foliage…), mai «leaf/fulla/hoja» sols (hi ha la «hoja de puerta»). Si es canvia el sufix, cal canviar la detecció.
- Pressupost: tiges i flors primer, les fulles omplen la resta (`budget.triangles`).
- Textos de la interfície en anglès al codi, amb català i castellà a part (com la resta d'extensions).
- Mòduls purs (`params`, `presets`) sense Qt ni IngeTrazo; el motor importa `core` quan construeix.

## Pendent

- **Panell fet (0.2.0)**: `panel.py` (presets, vista simple, mode expert, Plantar, Desa, Importa), `ui.py`/`wheel_guard.py`/`header_tools.py` copiats de la guia, `icons.py`, `texts.py`. Falta de la guia: l'**ull** per fila, el **cercador**, les disposicions desades i el «+» de la targeta; ara el mode expert mostra tots els ajustaments sense més.
- **Mai vist dins d'IngeTrazo**: les captures (`tools/shots.py`) són fora de pantalla; la capçalera de la safata, el tema real i el diàleg de color no s'han provat. Instal·lar només amb el vistiplau.
- **Plantar** ara és al centre de la vista (z = 0); falta plantar on es clica, escampar (parterres) amb variants, i editar al lloc una planta ja plantada.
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
