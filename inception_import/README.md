# Pasar `ig_components.ann` a INCEpTION para revisión manual

Lo que hay en esta carpeta:

| Archivo | Para qué |
|---|---|
| `ig_components.tsv` | El decreto **desde el Capítulo III** en WebAnno TSV 3.3, con 663 spans y 395 relaciones. **Es el que se importa.** El preámbulo y los capítulos I–II no tienen statements en el Excel (232 líneas sin spans) y se omiten. |
| `ig_components_spans.tsv` | El mismo decreto con los mismos 663 spans, **sin relaciones** (sin capa de relaciones en el encabezado). Sirve si solo se van a revisar los spans para NER. |
| `ig_components_sample.tsv` | Un extracto (16 líneas, 13 spans, 11 relaciones) para probar la configuración del proyecto antes de importar el archivo completo. |
| `brat_to_tsv.py` | Genera los dos TSV a partir de `statements/data/ig_components.{ann,txt}`. Al terminar, relee lo que escribió y falla si se perdió algún span o relación. |
| `instrucciones_inception.pdf` (+ `.html`, fuente) | Las mismas instrucciones para quien anota, más cómo compartir. |
| `lista_revision.xlsx` | Casos a revisar por prioridad, con el número de oración de INCEpTION. Lo genera `make_bundle.py`. |
| `paquete_inception/` | La carpeta que se comparte: los dos TSV, el PDF y la lista. La llena `make_bundle.py`. |
| `annotation.conf` | El mismo esquema en formato brat, por si se quiere abrir el `.ann` en brat. |

Los nombres de menús y opciones de abajo pueden variar un poco según la versión de INCEpTION. El paso 3 sirve justamente para comprobar que la configuración calza con el archivo antes de importar el documento completo.

## 0. Regenerar los archivos (desde la raíz del repo)

```
venv/Scripts/python.exe statements/scripts/build_triples.py
venv/Scripts/python.exe statements/scripts/validate_report.py
venv/Scripts/python.exe inception_import/brat_to_tsv.py
# imprimir instrucciones_inception.html a PDF (mismo nombre) si cambió
venv/Scripts/python.exe inception_import/make_bundle.py
```

En macOS/Linux, usa `venv/bin/python`. Si `validate_report.py` termina con un código distinto de 0, no importes.

## 1. Crear el proyecto y los tagsets

1. **Projects → Create new project**, por ejemplo `DS31-IG`.
2. **Settings → Tagsets → Create**:
   - `IG components`, con estas 7 etiquetas: `Attribute`, `AttributeProperty`, `Deontic`, `DirectObject`, `DirectObjectProperty`, `IndirectObject`, `IndirectObjectProperty`.
   - `IG relations`, con estas 8 etiquetas: `AttrDeontic`, `AttrObject`, `DeonticObject`, `AttrIndObject`, `DeonticIndObject`, `AttrHasProperty`, `ObjectHasProperty`, `IndObjectHasProperty`.
   - En ambos, desactiva **Annotators may add new tags** para que nadie invente etiquetas.

## 2. Crear las capas (Settings → Layers → Create)

**Capa de spans**
- Name: `IGComponent`. INCEpTION la guarda internamente como `webanno.custom.IGComponent`.
- Type: **Span**.
- Granularity: **Token-level**. Las comas y los puntos son tokens propios, así que se puede cortar justo antes de ellos.
- Overlap: **No overlap**. El modelo de NER es plano (BIO), y el archivo importado no tiene solapamientos.
- Allow crossing sentence boundaries: **no**. Un componente nunca cruza de línea.
- Feature: tipo **String**, nombre `label`, tagset `IG components`, marcado como requerido.

**Capa de relaciones**
- Name: `IGRelation`, Type: **Relation**, Attach to layer: `IGComponent`.
- Allow crossing sentence boundaries: **sí**. Hay 29 relaciones cuyos extremos están en líneas distintas, por ejemplo en las tablas.
- Feature: tipo **String**, nombre `label`, tagset `IG relations`.

## 3. Probar con el extracto

1. **Settings → Documents → Import**: sube `ig_components_sample.tsv` con el formato **WebAnno TSV v3.x** (o 3.3).
2. Ábrelo en **Annotation**. Deberías ver, por ejemplo, `buses` como `Attribute`, unido con `AttrHasProperty` a `destinados a la prestación de servicios…`, y `deberán` como `Deontic`. En total son 13 spans y 11 relaciones.
3. Si el documento abre pero **sin anotaciones**, los nombres internos no calzan:
   1. Anota cualquier palabra a mano.
   2. Exporta ese documento como WebAnno TSV 3.3.
   3. Mira la línea `#T_SP=…` del archivo exportado.
   4. Vuelve a generar los TSV con esos nombres, por ejemplo:
      ```
      venv/Scripts/python.exe inception_import/brat_to_tsv.py --span-layer webanno.custom.IGComponent --span-feature label --rel-layer webanno.custom.IGRelation --rel-feature label
      ```
4. Cuando el extracto se vea bien, **borra el documento de prueba**.

## 4. Importar el decreto completo

Importa `ig_components.tsv` igual que el extracto. INCEpTION guarda las anotaciones importadas como punto de partida, y cada anotador trabaja sobre su propia copia.

> Desde este momento, la copia en INCEpTION es la fuente de verdad. No vuelvas a importar encima un TSV regenerado: se perderían las correcciones hechas a mano. Si cambia el pipeline, importa el TSV nuevo como **otro** documento y compara.

## 5. Qué revisar a mano, en orden

Todo está listado en `statements/reports/edge_cases.csv` (columnas `stmt_no`, `element`, `tid`). Busca los textos en INCEpTION con la búsqueda del documento.

| Prioridad | `kind` en edge_cases.csv | Cuántos | Qué hacer |
|---|---|---|---|
| 1 | `ambiguous` | 36 | El texto aparece más de una vez en el párrafo y se eligió la ocurrencia más cercana al Attribute/Deontic. Confirma que sea la correcta. |
| 2 | `conflict_dropped` | 9 | La parte explícita de un Attribute entre corchetes (`[Titulares de] calefactores`) coincidía con un DirectObject explícito, así que se descartó. Decide si ahí hay un Attribute. |
| 3 | `bracket_stripped` | 79 | Se etiquetó solo la parte sin corchetes (`[Titulares de] Buses` → `buses`). Confirma que ese texto funciona como Attribute/Object en la oración. |
| 4 | `split` | 34 | La celda tenía `[AND]`/`[OR]`/`;` y se separó en fragmentos. Agrega los fragmentos que no se encontraron. |
| 5 | `snapped` | 4 | La celda del Excel terminaba a mitad de palabra y el span se extendió hasta el final de la palabra. |
| 6 | statements no ubicados | 5 filas (267, 329, 339, 347, 349) | Sus celdas no tienen span. Anótalas a mano si el texto está. |
| 7 | `non_literal`, motivo *not found* | ~350 celdas | Paráfrasis del Excel. Si el componente **sí** aparece en el texto con otras palabras, anótalo. Si no aparece, déjalo así. |

## 6. Convenciones para lo que anotes a mano

Son las mismas reglas que aplica el pipeline (`statements/scripts/span_rules.py`). Respetarlas hace que el modelo vea bordes consistentes:

- **Solo texto que está en el decreto.** Lo que el Excel pone entre corchetes es implícito y no se anota.
- **Sin artículo inicial** en Attribute, DirectObject e IndirectObject: `Ministerio del Medio Ambiente`, no `el Ministerio…`. Las Property sí empiezan con su conector (`que…`, `para…`, `destinados a…`).
- **Sin puntuación en los bordes**: nada de comas ni puntos al inicio o al final.
- **Una etiqueta por texto.** Si dos componentes compiten por el mismo texto, gana el que corresponde según la guía IG (la capa no permite solapamientos).
- **Listas** (`A, B y C` con `[AND]`): un span por elemento, no uno que cubra toda la lista.
- **Deontic**: solo el modal (`deberán`, `podrá`, `no podrán`, `solo podrán`), no el verbo del Aim.
- **Relaciones** en la dirección del esquema: Attribute → Deontic → Object, y componente → su Property.

Para la consistencia ayuda activar el recomendador **String matching** sobre `IGComponent` / `label` (**Settings → Recommenders**). Este recomendador sugiere la misma etiqueta donde vuelve a aparecer un texto ya anotado. Acepta cada sugerencia solo si cumple la guía: que un `deberán` aparezca en una oración no implica que sea el Deontic de ese statement.

Cuando termines un documento, márcalo como **Finished**.

## 7. Exportar de vuelta (para entrenar)

En la página de anotación, o en **Project → Export**, exporta en **WebAnno TSV 3.3** y guarda el archivo como `inception_import/reviewed/ig_components_reviewed.tsv`. El siguiente paso del pipeline (todavía por escribir) lo convertirá de vuelta a spans para el entrenamiento. Solo se usarán las líneas que caen dentro de un statement ubicado (`statement_span` en `ig_components.jsonl`) o que tienen alguna anotación revisada.
