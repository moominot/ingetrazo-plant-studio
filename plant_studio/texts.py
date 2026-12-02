# SPDX-License-Identifier: GPL-3.0-or-later
"""The extension's words: English in the code, Catalan and Spanish here."""
from __future__ import annotations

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


def tr(text: str) -> str:
    entry = _TABLE.get(text)
    if entry is None:
        return text
    lang = str(LANGUAGE() or "en").lower()
    if lang.startswith("ca"):
        return entry[0]
    if lang.startswith("es"):
        return entry[1]
    return text
