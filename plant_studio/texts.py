# SPDX-License-Identifier: GPL-3.0-or-later
"""The extension's words: English in the code, Catalan and Spanish here, the other languages in ``locale/*.json``."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

LANGUAGE = lambda: "en"  # noqa: E731 - setup() points it at IngeTrazo's

#: English -> (Catalan, Spanish)
_TABLE = {
    # the extension
    "Plant Studio": ("Plant Studio", "Plant Studio"),
    "Plant Studio…": ("Plant Studio…", "Plant Studio…"),
    "Show the tab: garden plants, light enough to plant by the hundred.": (
        "Mostra la pestanya: plantes de jardí, prou lleugeres per plantar-ne centenars.",
        "Muestra la pestaña: plantas de jardín, lo bastante ligeras para plantar centenares."),
    # groups
    "Presets": ("Predefinits", "Predefinidos"),
    "Shape": ("Forma", "Forma"),
    "Leaves": ("Fulles", "Hojas"),
    "Stems": ("Tiges", "Tallos"),
    "Flowers": ("Flors", "Flores"),
    "Detail": ("Detall", "Detalle"),
    # settings
    "Radius": ("Radi", "Radio"),
    "Height": ("Alçada", "Altura"),
    "Variant": ("Variant", "Variante"),
    "Length": ("Llargada", "Largo"),
    "Width": ("Amplada", "Ancho"),
    "Fold": ("Plec", "Pliegue"),
    "Colour": ("Color", "Color"),
    "Colour variation": ("Variació de color", "Variación de color"),
    "Thickness": ("Gruix", "Grosor"),
    "Size": ("Mida", "Tamaño"),
    "Per cluster": ("Per raïm", "Por racimo"),
    "Triangles": ("Triangles", "Triángulos"),
    "Two-sided leaves": ("Fulles de dues cares", "Hojas de dos caras"),
    "Half the width of the dome the leaves fill.": (
        "La meitat de l'amplada de la cúpula que omplen les fulles.",
        "La mitad del ancho de la cúpula que llenan las hojas."),
    "Same settings and same variant give the same plant.": (
        "Els mateixos ajustaments i la mateixa variant donen la mateixa planta.",
        "Los mismos ajustes y la misma variante dan la misma planta."),
    "As a fraction of the length.": ("Com a fracció de la llargada.", "Como fracción del largo."),
    "How much each leaf is folded along its midrib.": (
        "Quant es plega cada fulla per la nervadura.", "Cuánto se pliega cada hoja por el nervio."),
    "Each stem ends in a tuft of leaves.": (
        "Cada tija acaba en un manat de fulles.", "Cada tallo acaba en un manojo de hojas."),
    "At the base, times 1.": ("A la base, vegades 1.", "En la base, veces 1."),
    "Radius.": ("Radi.", "Radio."),
    "Flowers that share a spot, like an inflorescence.": (
        "Flors que comparteixen lloc, com una inflorescència.",
        "Flores que comparten sitio, como una inflorescencia."),
    "What the plant may cost: leaves fill whatever stems and flowers leave.": (
        "El que pot costar la planta: les fulles omplen el que deixen les tiges i les flors.",
        "Lo que puede costar la planta: las hojas llenan lo que dejan los tallos y las flores."),
    "Leaves wear their colour on both sides.": (
        "Les fulles porten el color per les dues cares.", "Las hojas llevan el color por las dos caras."),
    # kinds of plant, cover and cactus
    "Type": ("Tipus", "Tipo"),
    "Shrub": ("Mata", "Mata"),
    "Climber": ("Enfiladissa", "Trepadora"),
    "Cactus": ("Cactus", "Cactus"),
    "Cover": ("Cobertura", "Cobertura"),
    "Cover…": ("Cobreix", "Cubre"),
    "Rectangle": ("Rectangle", "Rectángulo"),
    "Silhouette": ("Silueta", "Silueta"),
    "Two corners: the climber covers that rectangle.": (
        "Dos cantonades: l'enfiladissa cobreix aquest rectangle.", "Dos esquinas: la trepadora cubre ese rectángulo."),
    "A click per point; Enter or a click on the first point closes it.": (
        "Un clic per punt; Intro o un clic al primer punt el tanca.",
        "Un clic por punto; Intro o un clic en el primer punto lo cierra."),
    "Draw the area to cover. Esc to finish.": ("Dibuixa la zona a cobrir. Esc per acabar.",
                                              "Dibuja la zona a cubrir. Esc para terminar."),
    "Covered «{name}», {n} triangles.": ("Coberta «{name}», {n} triangles.", "Cubierta «{name}», {n} triángulos."),
    "Click in the drawing to draw the area the climber covers; Esc to finish.": (
        "Clica al dibuix per dibuixar la zona que cobreix l'enfiladissa; Esc per acabar.",
        "Haz clic en el dibujo para dibujar la zona que cubre la trepadora; Esc para terminar."),
    "Leaves per m²": ("Fulles per m²", "Hojas por m²"),
    "How thickly the leaves grow. The budget below may allow fewer.": (
        "Com de atapeïdes creixen les fulles. El pressupost pot permetre'n menys.",
        "Cuán densas crecen las hojas. El presupuesto puede permitir menos."),
    "Vine spacing": ("Separació de sarments", "Separación de sarmientos"),
    "About how far apart the main stems start along the bottom.": (
        "Més o menys la distància entre les tiges principals a la base.",
        "Más o menos la distancia entre los tallos principales en la base."),
    "Off the surface": ("Separació de la superfície", "Separación de la superficie"),
    "How far the plant stands from the wall or ground.": (
        "A quina distància de la paret o el terra queda la planta.",
        "A qué distancia de la pared o el suelo queda la planta."),
    "Leaves flat": ("Fulles planes", "Hojas planas"),
    "1 = leaves lie against the surface, 0 = they stick out.": (
        "1 = les fulles s'enganxen a la superfície, 0 = en sobresurten.",
        "1 = las hojas se pegan a la superficie, 0 = sobresalen."),
    "Flowers per m²": ("Flors per m²", "Flores por m²"),
    "Flowers use the size and colour set under Flowers.": (
        "Les flors fan servir la mida i el color de Flors.", "Las flores usan el tamaño y el color de Flores."),
    "Kind": ("Classe", "Clase"),
    "0 columnar (with arms), 1 prickly pear (pads), 2 barrel, 3 agave (rosette), 4 large-leaf clump (strelitzia).": (
        "0 columnar (amb braços), 1 figuera de moro (pales), 2 de barril, 3 atzavara (roseta), 4 mata de fulla gran (estrelítzia).",
        "0 columnar (con brazos), 1 chumbera (palas), 2 de barril, 3 pita (roseta), 4 mata de hoja grande (estrelitzia)."),
    "Arms, pads or leaves": ("Braços, pales o fulles", "Brazos, palas u hojas"),
    "Arms of a columnar cactus, pads of a prickly pear, leaves of an agave, ribs of a barrel cactus.": (
        "Braços d'un cactus columnar, pales d'una figuera de moro, fulles d'una atzavara, costelles d'un cactus de barril.",
        "Brazos de un cactus columnar, palas de una chumbera, hojas de una pita, costillas de un cactus de barril."),
    "Tree": ("Arbre", "Árbol"),
    "Trunk height": ("Alçada del tronc", "Altura del tronco"),
    "Bare trunk below the crown.": ("Tronc nu sota la capçada.", "Tronco desnudo bajo la copa."),
    "Trunk radius": ("Radi del tronc", "Radio del tronco"),
    "At the base.": ("A la base.", "En la base."),
    "Branches": ("Branques", "Ramas"),
    "Each branch carries a tuft of leaves: more branches, a fuller crown.": (
        "Cada branca porta un manat de fulles: més branques, capçada més plena.",
        "Cada rama lleva un manojo de hojas: más ramas, copa más llena."),
    "Crown": ("Capçada", "Copa"),
    "0 round, 1 umbrella (stone pine), 2 conical.": (
        "0 rodona, 1 de para-sol (pi pinyoner), 2 cònica.", "0 redonda, 1 de sombrilla (pino piñonero), 2 cónica."),
    "Lean and twist": ("Inclinació i torsió", "Inclinación y torsión"),
    "How much the trunk leans and twists: olive trees are gnarled.": (
        "Quant s'inclina i es retorç el tronc: les oliveres són retorçudes.",
        "Cuánto se inclina y retuerce el tronco: los olivos son retorcidos."),
    "Gallery": ("Galeria", "Galería"),
    "Shrubs": ("Mates", "Matas"),
    "Climbers": ("Enfiladisses", "Trepadoras"),
    "Cacti": ("Cactus", "Cactus"),
    "Trees": ("Arbres", "Árboles"),
    "Randomize": ("Aleatori", "Aleatorio"),
    "Vary the settings a little and take a new variant. Press again for another: it always starts from the plant you chose.": (
        "Varia una mica els ajustaments i pren una variant nova. Torna a prémer-ho per a una altra: sempre parteix de la planta que has triat.",
        "Varía un poco los ajustes y toma una variante nueva. Púlsalo otra vez para otra: siempre parte de la planta que elegiste."),
    "Variant {n}.": ("Variant {n}.", "Variante {n}."),
    "Branch angle": (
        "Angle de les branques",
        "Ángulo de las ramas"),
    "Degrees from the vertical at which the main branches leave: a stone pine's are nearly flat.": (
        "Graus des de la vertical amb què surten les branques principals: les del pi pinyoner són gairebé planes.",
        "Grados desde la vertical con que salen las ramas principales: las del pino piñonero son casi planas."),
    "Fineness": (
        "Finor",
        "Finura"),
    "How many times the branches fork again: more is a finer, fuller crown (and more triangles of wood).": (
        "Quantes vegades es tornen a bifurcar les branques: més vol dir una capçada més fina i plena (i més triangles de fusta).",
        "Cuántas veces se vuelven a bifurcar las ramas: más es una copa más fina y llena (y más triángulos de madera)."),
    "Droop": (
        "Caiguda",
        "Caída"),
    "Bends the twigs down (positive) or up (negative).": (
        "Doblega els branquillons cap avall (positiu) o cap amunt (negatiu).",
        "Dobla las ramitas hacia abajo (positivo) o hacia arriba (negativo)."),
    "The trunk parts into this many stems low down, like an olive tree.": (
        "El tronc es divideix a baix en aquest nombre de tiges, com una olivera.",
        "El tronco se divide abajo en este número de tallos, como un olivo."),
    "Click the title to fold or unfold this group": (
        "Clic al títol per plegar o desplegar el grup",
        "Clic en el título para plegar o desplegar el grupo"),
    "The plants are schematic: they suggest a garden at a low cost and do not aim to look true to life.": (
        "Les plantes són esquemàtiques: suggereixen un jardí amb poc cost i no pretenen ser fidels a la realitat.",
        "Las plantas son esquemáticas: sugieren un jardín con poco coste y no pretenden ser fieles a la realidad."),
    # panel
    "Plant": ("Planta", "Planta"),
    "Click in the drawing where to plant it; Esc to finish.": (
        "Clica al dibuix on vulguis plantar-la; Esc per acabar.",
        "Haz clic en el dibujo donde quieras plantarla; Esc para terminar."),
    "Click where to plant. Esc to finish.": ("Clica on plantar. Esc per acabar.", "Haz clic donde plantar. Esc para terminar."),
    "Save preset…": ("Desa predefinit…", "Guardar predefinido…"),
    "Save these settings as a preset file.": (
        "Desa aquests ajustaments com a fitxer predefinit.", "Guarda estos ajustes como archivo predefinido."),
    "Save…": ("Desa…", "Guardar…"),
    "Import…": ("Importa…", "Importar…"),
    "Import preset…": ("Importa predefinit…", "Importar predefinido…"),
    "Use a preset file: these settings take its values.": (
        "Fa servir un fitxer predefinit: aquests ajustaments agafen els seus valors.",
        "Usa un archivo predefinido: estos ajustes toman sus valores."),
    "Expert mode": ("Mode expert", "Modo experto"),
    "Show every setting, not only the main ones.": (
        "Mostra tots els ajustaments, no només els principals.",
        "Muestra todos los ajustes, no solo los principales."),
    "Help": ("Ajuda", "Ayuda"),
    "Back to the default": ("Torna al valor per defecte", "Vuelve al valor por defecto"),
    "Choose a colour": ("Tria un color", "Elige un color"),
    "Planted «{name}», {n} triangles.": ("Plantada «{name}», {n} triangles.", "Plantada «{name}», {n} triángulos."),
    "Could not plant: {why}": ("No s'ha pogut plantar: {why}", "No se ha podido plantar: {why}"),
    "Preset saved: {name}": ("Predefinit desat: {name}", "Predefinido guardado: {name}"),
    "Preset imported: {name}": ("Predefinit importat: {name}", "Predefinido importado: {name}"),
    "Not a Plant Studio preset: {why}": ("No és un predefinit de Plant Studio: {why}",
                                         "No es un predefinido de Plant Studio: {why}"),
    "Plant Studio preset": ("Predefinit de Plant Studio", "Predefinido de Plant Studio"),
    "Custom": ("A mida", "A medida"),
    "<b>Plant Studio</b> makes light garden plants: a shrub from a few settings and a triangle budget. "
    "Pick a preset, change what you want and press <b>Plant</b>. A plant is a component: copy it and the copies "
    "share one mesh. Its colours are materials with a name (…- leaves, …- stems, …- flowers): edit them in the "
    "materials window and every copy changes. <b>Expert mode</b> shows every setting.": (
        "<b>Plant Studio</b> fa plantes de jardí lleugeres: una mata a partir d'uns pocs ajustaments i un pressupost "
        "de triangles. Tria un predefinit, canvia el que vulguis i prem <b>Planta</b>. Una planta és un component: "
        "si la copies, les còpies comparteixen una sola malla. Els colors són materials amb nom (…- leaves, "
        "…- stems, …- flowers): edita'ls a la finestra de materials i canvien totes les còpies. El <b>mode expert</b> "
        "mostra tots els ajustaments.",
        "<b>Plant Studio</b> hace plantas de jardín ligeras: una mata a partir de unos pocos ajustes y un presupuesto "
        "de triángulos. Elige un predefinido, cambia lo que quieras y pulsa <b>Planta</b>. Una planta es un "
        "componente: si la copias, las copias comparten una sola malla. Los colores son materiales con nombre "
        "(…- leaves, …- stems, …- flowers): edítalos en la ventana de materiales y cambian todas las copias. El "
        "<b>modo experto</b> muestra todos los ajustes."),
}


@lru_cache(maxsize=None)
def _catalogue(lang: str) -> dict:
    """The words of ``locale/<lang>.json``: the exact language first (pt-BR, zh-TW), then the same without its region."""
    files = {p.stem.lower(): p for p in (Path(__file__).parent / "locale").glob("*.json")}
    lang = lang.replace("_", "-")
    path = files.get(lang) or files.get(lang.split("-")[0]) or files.get({"pt": "pt-br", "zh": "zh-cn"}.get(lang.split("-")[0]))
    return json.loads(path.read_text(encoding="utf-8")) if path else {}


def tr(text: str) -> str:
    lang = str(LANGUAGE() or "en").lower()
    if lang[:2] in ("ca", "es"):
        entry = _TABLE.get(text)
        return text if entry is None else entry[0 if lang.startswith("ca") else 1]
    return text if lang.startswith("en") else _catalogue(lang).get(text, text)
