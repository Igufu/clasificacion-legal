# IG components summary

Each Excel row is mapped to the statement it describes; its Attribute, Attribute Property, Deontic, Direct Object (+ Property) and Indirect Object (+ Property) cells are looked up in the statement's own text, allowing whitespace / case / Spanish accent differences (so Excel `amoniaco` matches `amoníaco`). Bracketed cells contribute only their unbracketed part (`[Titulares de] Buses` -> `Buses`; never for Deontic), and `[AND]`/`[OR]`/`;` cells are split into fragments. Spans are word-aligned and trimmed (see `span_rules.py`). Any cell that still can't be found is dropped and counted as non-literal below. Spans of the same row are linked by binary relations: AttrDeontic, AttrObject, DeonticObject, AttrIndObject, DeonticIndObject, AttrHasProperty, ObjectHasProperty, IndObjectHasProperty.

**Validation: PASSED**

## Row outcomes

| status | rows |
|---|---|
| complete (Attribute + Deontic + DirectObject literal) | 41 |
| partial (2+ literal roles, core not complete) | 157 |
| single (1 literal role) | 98 |
| no literal span (row kept text, no spans) | 27 |
| all role cells empty (skipped) | 42 |
| **Excel rows total** | 365 |

## Literal vs. non-literal per role

A cell is **non-literal** when it is bracketed (implicit value) or when it is non-bracketed but doesn't appear in the statement's text even after whitespace / case / accent folding. Empty cells are excluded from the ratio.

| role | with value | verbatim | fuzzy | partial | non-literal | non-literal ratio | spans | empty cells |
|---|---|---|---|---|---|---|---|---|
| Attribute | 323 | 109 | 12 | 74 | 128 | 39.6% | 190 | 42 |
| AttributeProperty | 73 | 35 | 1 | 7 | 30 | 41.1% | 48 | 292 |
| Deontic | 323 | 132 | 7 | 0 | 184 | 57.0% | 138 | 42 |
| DirectObject | 322 | 101 | 25 | 26 | 170 | 52.8% | 177 | 43 |
| DirectObjectProperty | 100 | 52 | 8 | 5 | 35 | 35.0% | 72 | 265 |
| IndirectObject | 43 | 27 | 8 | 1 | 7 | 16.3% | 37 | 322 |
| IndirectObjectProperty | 1 | 1 | 0 | 0 | 0 | 0.0% | 1 | 364 |

Statement location: {'exact': 305, 'anchored': 55, 'not_found': 5}

## Spans and relations written

| kind | count |
|---|---|
| Attribute | 190 |
| AttributeProperty | 48 |
| Deontic | 138 |
| DirectObject | 177 |
| DirectObjectProperty | 72 |
| IndirectObject | 37 |
| IndirectObjectProperty | 1 |
| **T total** | 663 |
| R AttrDeontic | 89 |
| R AttrObject | 96 |
| R DeonticObject | 81 |
| R AttrIndObject | 20 |
| R DeonticIndObject | 16 |
| R AttrHasProperty | 43 |
| R ObjectHasProperty | 49 |
| R IndObjectHasProperty | 1 |
| **R total** | 395 |

## Non-literal rows

Non-bracketed Excel cells that still don't appear literally in the statement text, grouped by role. Full per-row detail: `reports/join.csv`, `reports/edge_cases.csv`.

<details>
<summary>attribute (23)</summary>

| stmt_no | excel_value |
|---|---|
| 19 | El Ministerio de Energía, en conjunto con el Ministerio de Transportes y Telecomunicaciones y el Ministerio del Medio Ambiente, en un plazo de 12 meses desde la entrada en vigencia del presente Decreto, promoverán el establecimiento de un marco no |
| 32 | Ministerio del Medio Ambiente |
| 39 | Secretaría Regional Ministerial del Medio Ambiente de la RM |
| 67 | empresas distribuidoras de combustibles |
| 84 | Operadores de las instalaciones de almacenamiento/distribución de combustibles líquidos Clase I |
| 195 | Fabricantes representantes legales de grupos electrógenos, o sus distribuidores o importadores |
| 202 | Empresas productora de cerdos |
| 205 | Titulares de planteles de porcinos |
| 227 | Ministerio del Medio Ambiente |
| 270 | Servicio Agrícola y Ganadero Servicio Agrícola y Ganadero (SAG), y a la Corporación Nacional Forestal (CONAF) |
| 271 | Corporación Nacional Forestal |
| 283 | Gobierno Regional Metropolitano de Santiagoel Gobierno Regional de la Región Metropolitana de Santiago, en coordinación con el Ministerio de Vivienda y Urbanismo, el Ministerio de Obras Públicas, el Ministerio deTransportes y Telecomunicaciones, y otras instituciones con atribuciones para la construcción de infraestructura pública |
| 305 | SEREMI del Medio Ambiente la SEREMI del Medio Ambiente en coordinación con la SEREMI de Energía RM y la SEREMI de Vivienda y Urbanismo RM |
| 319 | Ministerio de Agricultura a través de la CONAF |
| 329 | Organismos competentes |
| 339 | Organismos competentes |
| 346 | SEREMI de Salud |
| 347 | SEREMI de Educación RM |
| 349 | Organismos competentes |
| 350 | Gobierno Regional de la Región Metropolitana de Santiago |
| 354 | Intendente |
| 361 | Superintendencia del Medio Ambiente |
| 364 | Servicios públicos |

</details>

<details>
<summary>attribute_property (24)</summary>

| stmt_no | excel_value |
|---|---|
| 7 | cuyos motores sean mecánicamente aptos para cumplir con niveles máximo de un estándar superior a los exigidos por las normas de emisión vigentes |
| 8 | cuyos motores sean mecánicamente aptos para cumplir con niveles máximo de un estándar superior a los exigidos por las normas de emisión vigentes |
| 57 | grado Nº5 y Nº6, empleados como combustible para calderas y hornos de procesos industriales |
| 73 | derivados del petróleo de Clase I |
| 74 | derivados del petróleo de Clase I |
| 92 | de potencia <1 MWt |
| 93 | de potencia ≤1 MWt |
| 94 | de potencia ≥1 MWt |
| 98 | existentes |
| 133 | de potencia menor a 20 MWt y mayor o igual a 10 MWt |
| 138 | con monitoreo continuo validado por la Superintendencia del Medio Ambiente |
| 141 | de potencia térmica mayor o igual a 20 MWt |
| 145 | de potencia térmica mayor o igual a 20 MWt |
| 147 | de potencia térmica mayor o igual a 20 MWt |
| 151 | existentes |
| 152 | existentes |
| 153 | existentes |
| 189 | existentes |
| 198 | de desplazamiento volumétrico por cilindro del motor mayor o igual a 30 litros |
| 200 | de potencia neta del motor superior o igual a 50 kilowatts (kW) |
| 216 | para producción de carne |
| 217 | para producción de carne |
| 218 | para producción de carne |
| 243 | certificados según D.S.N°39 de 2011 |

</details>

<details>
<summary>deontic (16)</summary>

| stmt_no | excel_value |
|---|---|
| 55 | podrá |
| 99 | deberán |
| 104 | deberán |
| 129 | debe |
| 133 | deberán |
| 136 | deberán |
| 140 | deberá |
| 152 | podrán |
| 176 | solo podrán |
| 178 | solo podrán |
| 187 | deberán |
| 189 | deberán |
| 202 | deberán |
| 248 | deberán |
| 267 | podrá |
| 347 | podrá |

</details>

<details>
<summary>direct_object (168)</summary>

| stmt_no | excel_value |
|---|---|
| 8 | mismos procesos de análisis técnicos para homologación estandares vigentes |
| 10 | Programa de incentivos de Reducción de Emisiones y de Eficiencia Energetica |
| 13 | Programa de implementación de una zona de baja emisión en la RMS |
| 19 | establecimiento de marco normativo estandares eficiencia energética |
| 20 | estrategia de incentivos |
| 21 | cupo exclusivo de al menos 5% de las nuevas inscripciones |
| 22 | su motor |
| 23 | su motor |
| 27 | emisión continuada por el tubo de escape por mas de 5 segundos |
| 30 | Implementacion de Método de control de emisiones del número de partículas en la vía pública de vehiculos diesel |
| 32 | revisión normas de ingreso de vehículos livianos y medianos |
| 34 | etiqueta mencionada (ART 17) |
| 38 | cumplimiento de la medida (ART 18) |
| 41 | Tabla III 8. Límites máximos de emisión provenientes del sistema de escape en gramos por kilowatt hora (g/kWh) y en gramos por caballos de fuerza al freno hora (g/bhp-h) |
| 43 | certificado de origen sobre tipo o familia de motor de la maquinaria nueva cumple con lo exigido (T 8, 9 o 10) |
| 45 | Requisitos para el combustible diésel tipo grado A1. Tabla IV-1 |
| 47 | Requisitos de propiedades de gasolina para motores de ignición. Tabla IV-2 |
| 54 | exigencia ART. 22 |
| 55 | la no aplicación de la exigencia de biocombustible |
| 56 | dicho combustible |
| 57 | Requisitos para petróleos combustibles grado 5 y 6 para uso en calderas y hornos de procesos industriales. Tabla IV-3 |
| 59 | Requisitos para el kerosene doméstico e industrial Tabla IV 4 |
| 61 | Requisitos para el gas licuado de petróleo de uso vehicular. Tabla IV-5 |
| 63 | Requisitos para el gas licuado de petróleo de uso doméstico, industrial y comercial. Tabla IV-6 |
| 68 | control de calidad |
| 74 | elementos permitan capturar vapores durante operaciones |
| 75 | de equipos de captura y porterior recuperación/ eliminación de vapores |
| 76 | equipos que recurpere / elimine 95% vapores |
| 81 | exigencias DS 160/2008 |
| 84 | informe que de cuenta del cumplimiento de las disposiciones contenidas y medidas que se adoptarán si fuese necesario, |
| 87 | envio informe anual de cumplimiento de todas las exigencias relacionadas con la recuperación de vapores |
| 91 | Límite máximo de emisión de MP para fuentes estacionarias Tabla VI 1 |
| 92 | Límite máximo de emisión de MP para fuentes estacionarias Tabla VI 1 |
| 93 | Límite máximo de emisión de MP para fuentes estacionarias Tabla VI 1 |
| 94 | Límite máximo de emisión de MP para fuentes estacionarias Tabla VI 1 |
| 95 | excepciones temporales |
| 96 | normas de emisión por conceptración del DS 13/2011 |
| 97 | limite de emisión para MP en 30 mg/m³N |
| 99 | condicion (art 37) |
| 100 | listado de aquellas calderas que cumplan con lo establecido en art 37 |
| 101 | Límite máximo de emisión de SO para fuentes estacionarias. Tabla VI-2 |
| 102 | Límite máximo de emisión de SO para fuentes estacionarias. Tabla VI-2 |
| 103 | Límite máximo de emisión de SO para fuentes estacionarias. Tabla VI-2 |
| 106 | Límite máximo de emisión de SO para fuentes estacionarias. Tabla VI-2 |
| 107 | Límite máximo de emisión de SO para fuentes estacionarias. Tabla VI-2 |
| 108 | evaluación del cumplimiento de las metas de emisión de 5 establecimientos |
| 109 | resultados de evaluación del cumplimiento de las metas de emisión de 5 establecimientos |
| 110 | Límite máximo de emisión de CO para fuentes estacionarias. Tabla VI-3 |
| 112 | Límite máximo de emisión de CO para fuentes estacionarias. Tabla VI-3 |
| 113 | Límite máximo de emisión de CO para fuentes estacionarias. Tabla VI-3 |
| 114 | Límite máximo de emisión de NOx para fuentes estacionarias. Tabla VI 4 |
| 122 | certificado de origen del fabricante que |
| 123 | registro de fuentes estacionarias de RMS |
| 126 | cambios de combustible u otra condicion que incida en emisiones |
| 129 | que no supera parámetros |
| 130 | mediciones con frecuencia descrita Tabla VI-7: Frecuencia de Medición |
| 131 | emisiones MP NOx So |
| 133 | instrumentación industrial |
| 135 | medidas en los gases de combustion que permitan estimar nivel de actividad de la fuente y sus emisiones |
| 137 | instrumentación |
| 138 | instrumentación |
| 140 | sistema de monitoreo continuo |
| 141 | acreditacion de emisiones con metodos de Art 46 |
| 144 | valores |
| 145 | datos del monitoreo continuo |
| 146 | protocolos cumplimiento art (54) |
| 156 | emisión másica superior a la autorizada vigente |
| 157 | procesos existentes con concentraciones máximas Tabla VI-11: Emisiones tope por contaminante para grandes establecimientos existentes. |
| 158 | Tabla VI-12: Límites máximos de emisión complementarios para fuentes estacionarias de grandes establecimientos existentes] |
| 161 | listado de grandes establecimeintos nuevos y existentes |
| 163 | planes de reducción de emisiones |
| 164 | aprobación e planes |
| 165 | criterios de evaluación indicados en los Artículos 63 y siguientes. |
| 166 | normas de emisión por concentración Art.58 |
| 169 | situación registrada repecto al cumplimiento de su emisión y compensación |
| 174 | programas de compensación de emisiones |
| 177 | emisiones cedidas |
| 178 | emisiones por reduccion adicionales |
| 181 | emisiones de las modificaciones o ampliaciones |
| 184 | condiciones Tabla VI-14: Emisión máxima proyectos |
| 186 | programa preliminar de compensaciones de emisiones |
| 191 | estudio de emisiones COV |
| 192 | limites máximos de emision de CO, HC, HCNM, NOx MP |
| 196 | certificado de origen |
| 197 | protocolo para el desarrollo de la medición |
| 202 | medidas para reducir emisiones de amoniaco |
| 205 | plan de cumplimiento de exigencia art 70 |
| 206 | plan de cumplimiento exigencia |
| 209 | acciones de aseguramiento de buen manejo guano |
| 212 | retiro guano |
| 215 | retiro guano |
| 216 | guano del plantel |
| 218 | retiro guano |
| 223 | medida art 74 |
| 224 | calefactores nuevos que incumplan limite art 83 |
| 225 | medida art 75 |
| 229 | medida art 77 |
| 232 | medida ART 78 |
| 234 | medida ART 78 |
| 236 | medida ART 79 |
| 243 | límites de emisión ART 83 |
| 244 | incumplimiento art 83 |
| 246 | listado de calefactores a leña y pellet de madera que cumplan con la norma de emision art 83 |
| 247 | informacion para consumidores acerca de las restricciones de uso de calefactores que los afectan |
| 255 | estandares técnicos para el acondicionamiento |
| 257 | estudio para diseño de viviendas de baja demanda térmica |
| 259 | estudio que evalúe las mejores alternativas disponibles para la generacion de proyectos de vivienda y calefaccion sustentable |
| 261 | resultados del estudio |
| 262 | informe de pre-factibilidad sobre creación de un sistema de certificación de emisiones y/o etiquetado de emisiones y eficiencia energética |
| 264 | canales que permitan ir mejorando especificaciones técnicas de los artefactos que se vendan en el mercado |
| 268 | hojas secas y todo tipo de residuos |
| 270 | medida ART 95 y 96 |
| 273 | programa de minimización de quemas agricolas |
| 274 | programa de minimización de quemas agricolas |
| 276 | aprobación recursos del FNDR u otras fuentes de financiamiento |
| 277 | programa gestión de áreas verdes |
| 278 | programa para gestión de masas de vegetación |
| 279 | aumento areas verdes |
| 280 | sistema oficial, actualizado y público de áreas verdes urbanas |
| 281 | obtención recursos |
| 282 | realización estudios de factibilidad técnica y economica |
| 284 | documentos MINVU |
| 285 | Plan de desarrollo Intermodal RMS |
| 287 | Municipio de Santiago |
| 289 | cooperación técnica espcecializada en temas de transito y transporte |
| 291 | acciones que peuda desarrollar organismos de la sociedad civil |
| 292 | Implementación programas y acciones |
| 294 | incorporar temas de prevención y descontaminación atmosférica de la RMS |
| 296 | Plan capacitacion |
| 297 | programa capacitación y concientización |
| 301 | incorporacion de contenidos en páginas web instituciones públicas RMS |
| 303 | Programa Integral Educación Energética |
| 304 | niveles de emisión de equipos de calefacción |
| 309 | Programa de Fiscalización POGEC |
| 311 | información POGEC |
| 314 | Implementación Plan de gestión de tránsito |
| 315 | prohibición de estacionamiento, sentidos y honorarios exclusivos |
| 316 | detalle de medidas consideradas |
| 318 | fechas, horarios, zonas y perimetros especiales y excepciones |
| 319 | fiscalización DS N100/1990 |
| 320 | fiscalización DS18/2001 |
| 321 | artefactos de calección |
| 324 | fechas, horarios, zonas, perímetros, excepciones restricción |
| 326 | medida de prohibición de artefactos de calefacción residencial que usen leña u otros derivados de la madera en la RMS |
| 327 | modificación actividad física |
| 329 | fiscalización |
| 333 | fechas, horarios, zonas, corredores ambientales, perimetros especiales y excepciones |
| 336 | medida de prohibición de artefactos de calefacción residencial que utilicen leña u derivados de la madera |
| 337 | modificación de la actividad fisica en colegios |
| 338 | clases educación física |
| 339 | fiscalización |
| 340 | programa aspirado y lavado de calles |
| 342 | medidas de restriccion vehicular Tabla XII 3: Restricción Vehicular - Emergencia Ambiental |
| 343 | fechas, horarios, zonas, corredores ambientales, perimetros especiales y excepciones |
| 346 | medida de prohibición de artefactos de calefacción residencial que utilicen leña u derivados de la madera |
| 347 | modificación de la actividad fisica en colegios |
| 348 | clases educación física |
| 349 | fiscalización |
| 350 | programa aspirado y lavado de calles |
| 354 | medidas de prevención/mitigación |
| 355 | situación preemergencia y emergencia para MP10 y MP2,5 |
| 356 | declaración episodio critico o adoptar medidas correspondientes a niveles menos estricto |
| 357 | situación de episodios e alterta, preemergencia y emergencia fuera POGEC |
| 358 | medidas del PDDA |
| 359 | estado de avance de las medidas PDDA |
| 360 | estado de avance de las medidas PDDA |
| 361 | informe de avance medidas del plan y fiscalización |
| 362 | informe de avance medidas del plan y fiscalización |

</details>

<details>
<summary>direct_object_property (33)</summary>

| stmt_no | excel_value |
|---|---|
| 20 | para compra de vehiculos de cero y baja emisión |
| 33 | con indicación de los niveles de emisiones de gases obtenidos en el proceso de homologación que establece el D.S. N°54, de 1997, del Ministerio de Transportes y Telecomunicaciones, que deberá contemplar mecanismos para la difusión de la información a los consumidores. |
| 55 | al combustible utilizado en pruebas experimentales temporales(art 22) |
| 69 | propiedades de las combustibles que se expenden o distribuyan RMS |
| 79 | que aseguren captura de 90% de vapores desplazados |
| 89 | para registro de todos los componentes de la cadena de distribución de combustibles |
| 98 | de energía eléctrica o mécanica y calor producido |
| 158 | en reemplazo de los establecidos en los artículos 36, 37, 38, 40 y 41 |
| 177 | por actividades o establecimientos que cierren o deban cerrar por incumplimiento de normativa ambiental o por término de vida útil |
| 195 | tipo o familia de grupo electrógneo nuevo cumple con lo exigido con Tablas |
| 196 | tipo o familia de grupo electrógneo nuevo cumple con lo exigido con Tablas |
| 219 | registro del periodo de cada actividad que contenga el deatlle de las acciones del transporte , acopio y aplicación del guano |
| 223 | ZONA A uso de artefactos a pellet madera y prohibido uso de calderas de calefaccion de uso domiciliario |
| 231 | que utilicen o puedan utilizar leña, carbón vegetal y otros derivados de la madera |
| 233 | que utilicen o puedan utilizar leña, carbón vegetal y otros derivados de la madera |
| 241 | que posean emisiones de MP según Tabla VII-1 Emisión de calefactores |
| 254 | para acondicionamiento térmico de viviendas que utilicen leña para calefección |
| 269 | parar quema de rastrojos y cualquier tipo de vegetación viva o muerta en terrenos agricolas, ganaderos o forestal |
| 281 | ampliando cobertura y utilizando tecnología certificada para recolección de polvo |
| 283 | construccion de 300 kilométro de ciclorutas y 3000 biciestacionamientos públicos en elmarco del plan maestro de ciclovias del gran santiago |
| 287 | promoción de acciones para implementación de la zona verde para el transporte en STGO ZVTS iniciativa inscrita en NAMA acción de mitigación nacionalmente apropiada |
| 288 | temas de emisión de gases efecto invernadero, sistema de medición, reporte y verificacion, facilitación de acceso a oportunidades de fondos disponibles en el marco del financiamiento del clima y promoción internacional |
| 290 | objetivo inciar el diseño, desarrollo e implementación de programas relalivos a la prevención y descontaminación atmosferica |
| 293 | en calidad de aire |
| 296 | en creación/gestión/promoción y aplcación instrumentos de gestión ambiental local, con énfasis en la implementación de medidas establecidas en el presente Plan de Prevención y Descontaminación Atmosférica. |
| 297 | en materias calidad de aire y DA |
| 298 | sobre experiencias y resultados de la dimension ambiental |
| 305 | sobre calefaccion residencial |
| 313 | medidas tendientes a agilizar viajes y compensar efectos de reduccion de oferta de transporte por restricción en GEC |
| 315 | para uso de vías por el transporte público |
| 319 | establece prohibición de quemas agrícolas RMS |
| 320 | establece prohibición de circulación de vehiculos de carga según antigüedad |
| 347 | abordando objetivos de aprendizaje que impliquen menor desplazamiento, idealmente realizándolas bajo techo. |

</details>

<details>
<summary>indirect_object (6)</summary>

| stmt_no | excel_value |
|---|---|
| 99 | SEC |
| 100 | MMA |
| 125 | Superintendencia del Medio Ambiente |
| 297 | miembros organizaciones de interes publico |
| 302 | municipios RMS |
| 360 | Superintendencia del Medio Ambiente |

</details>

## Bracketed (implicit) cells with no span

Bracketed cells whose explicit remainder (if any) is not in the text; counted here for reference.

<details>
<summary>attribute (105)</summary>

| stmt_no | excel_value |
|---|---|
| 8 | [Titulares de Buses] |
| 16 | [Ministerio de Transportes y Telecomunicaciones] |
| 23 | [Titulares de] vehículos en reparación/en labores de reparto |
| 25 | [Carabineros de Chile e inspectores fiscales y municipales] |
| 29 | [Carabineros de Chile e inspectores fiscales y municipales] |
| 31 | [el Ministerio de Medio Ambiente en conjunto con el Ministerio de Transportes y Telecomunicaciones] |
| 36 | [el Ministerio de Obras Públicas, el Ministerio de Vivienda y Urbanismo y el Ministerio de Salud] |
| 38 | [el Ministerio de Obras Públicas, el Ministerio de Vivienda y Urbanismo y el Ministerio de Salud] |
| 48 | [Distribuidores/expendedores de] gasolina |
| 50 | [Distribuidores/expendedores de] gasolina |
| 54 | [Titulares de] combustible de pruebas experimentales |
| 56 | [Titulares de] combustible de pruebas experimentales |
| 68 | [empresas distribuidoras de combustibles] |
| 70 | [Ministerio de Energía] |
| 71 | [Ministerio de Energía] |
| 73 | [Titulares de] instalaciones de almacenamiento de combustibles liquidos |
| 74 | [Titulares de] instalaciones de almacenamiento de combustibles liquidos |
| 77 | [Titulares de] equipos de recuperación y/o eliminación de vapores |
| 80 | [Titulares de tanques que almacenen combustibles líquidos] |
| 83 | [Titulares de instalaciones de almacenamiento de combustibles liquidos, nstalaciones de distribución, de equipos de recuperación y/o eliminación de vapores, de camiones tanques, de tanques que almacenen combustibles líquidos] |
| 87 | [Superintendencia de Electricidad y Combustibles] |
| 88 | [Superintendencia de Electricidad y Combustibles] |
| 90 | [Superintendencia de Electricidad y Combustibles] |
| 95 | [Titulares exentos] |
| 96 | [Titulares de] fuentes sujetas al D.S. N°13/2011 del Ministerio del Medio Ambiente |
| 98 | [Titulares de] calderas |
| 99 | Titulares de [calderas] |
| 104 | [Titulares de] fuentes estacionarias |
| 107 | [Titulares de] fuentes estacionarias |
| 109 | [Superintendencia del Medio Ambiente] |
| 112 | [Titulares de] fuentes estacionarias |
| 113 | [Titulares de] fuentes estacionarias |
| 115 | [Titulares de] fuentes estacionarias |
| 116 | [Superintendencia del Medio Ambiente] |
| 117 | [Titulares de] fuentes estacionarias |
| 120 | [Titulares de] fuentes estacionarias |
| 124 | [Superintendencia del Medio Ambiente] |
| 128 | [Titulares de] fuentes estacionarias |
| 129 | [Titulares de] fuentes estacionarias |
| 133 | [Titulares de] calderas y procesos con combustión |
| 141 | [Titulares de] calderas [AND] [Titulares de] procesos con combustión |
| 143 | [Titulares de] calderas y procesos con combustión |
| 144 | [Titulares de] calderas y procesos con combustión |
| 145 | [Titulares de] calderas y procesos con combustión |
| 147 | [Titulares de] calderas y procesos con combustión |
| 151 | [Titulares de] grandes establecimientos |
| 152 | [Titulares de] grandes establecimientos |
| 153 | [Titulares de] grandes establecimientos |
| 156 | [Ministerio del Medio Ambiente] |
| 163 | [SEREMI del Medio Ambiente] |
| 164 | [SEREMI del Medio Ambiente] |
| 165 | [SEREMI del Medio Ambiente] |
| 166 | [SEREMI del Medio Ambiente] |
| 170 | [Superintendencia del Medio Ambiente] |
| 181 | [Titulares de] proyectos y actividades que ingresen modificaciones SEIA |
| 184 | [Titulares de] proyectos y actividades que ingresen SEIA |
| 185 | [Titulares de] proyectos y actividades que ingresen SEIA |
| 186 | [Titulares de] proyectos y actividades que ingresen SEIA |
| 187 | [Titulares de] proyectos y actividades que ingresen SEIA |
| 188 | [SEREMI del Medio Ambiente] |
| 189 | [Titulares de] grandes establecimientos |
| 198 | [Titulares de grupos electrógenos] |
| 200 | [Titulares de] grupos electrógenos |
| 201 | [Titulares de] planteles de porcinos |
| 203 | [Titulares de] planteles de porcinos |
| 207 | [Titulares de] planteles de porcinos |
| 211 | [Titulares de] planteles de aves de corral |
| 212 | [Titulares de] planteles de aves de corral |
| 214 | [Titulares de] planteles de aves de corral |
| 215 | [Titulares de] planteles de aves de corral |
| 217 | [Titulares de] planteles de aves de corral |
| 218 | [Titulares de] planteles de aves de corral |
| 221 | [Usuarios de] artefactos de calefacción residencial |
| 222 | [Usuarios de] artefactos de calefacción residencial |
| 228 | [Usuarios de] artefactos de calefacción residencial |
| 230 | [Usuarios de] calefactores |
| 233 | [Usuarios de] calefactores |
| 240 | [SEREMI del Medio Ambiente] |
| 241 | [Comercializadores de] calefactores |
| 255 | [Ministerio de Vivienda y Urbanismo] |
| 256 | [Ministerio de Vivienda y Urbanismo] |
| 263 | [Ministerio del Medio Ambiente en conjunto con Ministerio de Energía] |
| 264 | [Ministerio del Medio Ambiente en conjunto con Ministerio de Energía] |
| 267 | [el Ministerio del Medio Ambiente en conjunto con el Ministerio de Energía] |
| 268 | [Toda persona] |
| 269 | [Titulares/operadores de] terrenos agrícolas, ganaderos o de aptitud forestal |
| 274 | [Ministerio de Agricultura] |
| 276 | [Gobierno Regional Metropolitano de Santiago] |
| 277 | [Gobierno Regional Metropolitano de Santiago] |
| 278 | [Gobierno Regional Metropolitano de Santiago] |
| 291 | [el Ministerio del Medio Ambiente, junto con la Intendencia Regional Metropolitana, Ministerios y Servicios competentes] |
| 293 | [la SEREMI del Medio Ambiente en conjunto con la SEREMI de Educación RM] |
| 294 | [la SEREMI del Medio Ambiente en conjunto con la SEREMI de Educación RM] |
| 296 | [SEREMI del Medio Ambiente] |
| 297 | [SEREMI del Medio Ambiente] |
| 298 | [SEREMI del Medio Ambiente] |
| 300 | [SEREMI del Medio Ambiente] |
| 301 | [SEREMI del Medio Ambiente] |
| 314 | [Ministerio de Transportes y Telecomunicaciones, a través de la SEREMI de Transportes y Telecomunicaciones RM] |
| 315 | [Ministerio de Transportes y Telecomunicaciones, a través de la SEREMI de Transportes y Telecomunicaciones RM] |
| 316 | [Ministerio de Transportes y Telecomunicaciones, a través de la SEREMI de Transportes y Telecomunicaciones RM] |
| 334 | [Titulares de] establecimientos |
| 335 | [Titulares de] calefactores de uso residencial |
| 344 | [Titulares de] establecimientos |
| 345 | [Titulares de] calefactores de uso residencial |

</details>

<details>
<summary>attribute_property (6)</summary>

| stmt_no | excel_value |
|---|---|
| 211 | para producción de huevos [AND] que NO posean instalaciones de aves en piso |
| 212 | para producción de huevos [AND] que NO posean instalaciones de aves en piso |
| 214 | para producción de huevos [AND] que posean instalaciones de aves en piso |
| 215 | para producción de huevos [AND] que posean instalaciones de aves en piso |
| 334 | [fuentes estacionarias] |
| 344 | [fuentes estacionarias] |

</details>

<details>
<summary>deontic (168)</summary>

| stmt_no | excel_value |
|---|---|
| 10 | [deberá] |
| 11 | [deberá] |
| 15 | [deberá] |
| 16 | [deberá] |
| 19 | [deberán] |
| 20 | [deberá] |
| 22 | [no deben] |
| 23 | [pueden] |
| 24 | [deberán] |
| 25 | [deberán] |
| 26 | no [podrán] |
| 27 | no [podrán] |
| 28 | [deberán] |
| 29 | [deberán] |
| 30 | [deberán] |
| 31 | [deberán] |
| 32 | [deberá] |
| 39 | [deberá] |
| 48 | [no deben] |
| 50 | no [podrán] |
| 54 | [no deben] |
| 66 | [deberá] |
| 67 | [deberán] |
| 80 | [deberán] |
| 85 | [deberá] |
| 86 | [deberá] |
| 89 | [deberá] |
| 90 | [deberá] |
| 92 | [no deben] |
| 93 | [no deben] |
| 94 | [no deben] |
| 95 | [deberán] |
| 96 | [deberán] |
| 100 | [deberá] |
| 102 | [no deben] |
| 103 | [no deben] |
| 107 | [no deben] |
| 109 | [deberá] |
| 113 | [no deben] |
| 115 | [no deben] |
| 117 | [deberá] |
| 121 | [podrán] |
| 135 | [deberá] |
| 137 | [no deben] |
| 138 | [no deben] |
| 144 | [no deben] |
| 147 | [deberán] |
| 156 | [no podrá] |
| 158 | [deberán] |
| 166 | [deberá] |
| 169 | [deberá] |
| 170 | [deberá] |
| 173 | [deberá] |
| 174 | [deberá] |
| 177 | [no deben] |
| 183 | [deberá] |
| 197 | [deberá] |
| 204 | [no deben] |
| 206 | [deberá] |
| 211 | [podrán] |
| 212 | [deberán] |
| 214 | [no deben] |
| 215 | [deberán] |
| 217 | [no deben] |
| 218 | [deberán] |
| 220 | [deberá] |
| 221 | [no deben] |
| 222 | solo [podrán] |
| 223 | [deberá] |
| 224 | [no deben] |
| 225 | [deberá] |
| 226 | [deberá] |
| 227 | [deberá] |
| 228 | [no deben] |
| 229 | [deberá] |
| 230 | [no deben] |
| 231 | [no deben] |
| 232 | [no deben] |
| 234 | [deberá] |
| 235 | [no deben] |
| 236 | [deberá] |
| 237 | [deberá] |
| 239 | [deberá] |
| 240 | [deberá] |
| 241 | solo [podrán] |
| 243 | [no deben] |
| 244 | [deberá] |
| 245 | [deberá] |
| 246 | [deberá] |
| 247 | [deberá] |
| 250 | [deberá] |
| 253 | [deberá] |
| 254 | [deberá] |
| 255 | [deberá] |
| 256 | [deberá] |
| 257 | [deberá] |
| 259 | [deberá] |
| 260 | [deberá] |
| 262 | [deberán] |
| 263 | [deberán] |
| 264 | [deberán] |
| 265 | [deberán] |
| 268 | [no debe] |
| 269 | [no deben] |
| 270 | [deberán] |
| 272 | [deberán] |
| 273 | [deberá] |
| 274 | [deberá] |
| 275 | [deberá] |
| 276 | [deberá] |
| 277 | [deberá] |
| 278 | [deberá] |
| 279 | [deberá] |
| 280 | [deberá] |
| 281 | [deberá] |
| 282 | [deberá] |
| 285 | [deberá] |
| 286 | [deberá] |
| 287 | [deberán] |
| 288 | [deberá] |
| 289 | [deberá] |
| 290 | [deberán] |
| 291 | [deberán] |
| 292 | [deberán] |
| 293 | [deberán] |
| 294 | [deberán] |
| 295 | [deberá] |
| 296 | [deberá] |
| 297 | [deberá] |
| 298 | [deberá] |
| 299 | [deberá] |
| 300 | [deberá] |
| 301 | [deberá] |
| 302 | [deberá] |
| 303 | [deberá] |
| 304 | [deberá] |
| 305 | [deberán] |
| 306 | [deberán] |
| 309 | [deberán] |
| 311 | [deberán] |
| 313 | [deberá] |
| 314 | [deberá] |
| 316 | [deberá] |
| 317 | [deberá] |
| 321 | solo [podrán] |
| 323 | [deberá] |
| 326 | [deberá] |
| 329 | [deberán] |
| 330 | [deberá] |
| 332 | [deberá] |
| 336 | [deberá] |
| 339 | [deberán] |
| 340 | [deberá] |
| 342 | [deberá] |
| 346 | [deberá] |
| 349 | [deberán] |
| 350 | [deberá] |
| 352 | [deberá] |
| 353 | [deberá] |
| 354 | [deberá] |
| 355 | [deberá] |
| 357 | [deberá] |
| 358 | [deberá] |
| 359 | [deberá] |
| 361 | [deberá] |
| 362 | [deberá] |
| 364 | [deberán] |
| 365 | [deberán] |

</details>

<details>
<summary>direct_object (2)</summary>

| stmt_no | excel_value |
|---|---|
| 179 | entre diversos tipos de fuentes, actividades [and] sectores economicos |
| 267 | esquemas de incentivos la transferencia tecnológica [AND] esquemas tarifarios especialmente concebidos para la promoción de energías y tecnologías con el menor impacto ambiental. |

</details>

<details>
<summary>direct_object_property (2)</summary>

| stmt_no | excel_value |
|---|---|
| 1 | cuyas emisiones contaminantes no superen niveles máximos literales a1 [OR] a2 |
| 120 | [de emisiones] |

</details>

<details>
<summary>indirect_object (1)</summary>

| stmt_no | excel_value |
|---|---|
| 87 | Secretaría Regional Ministerial del Medio Ambiente de la RM [AND] Superintendencia de Medio Ambiente |

</details>

## Split cells

Cells split on `[AND]`/`[OR]`/`;` into fragment spans.

<details>
<summary>split (34)</summary>

| stmt_no | element | excel_value | tid | note |
|---|---|---|---|---|
| 21 | direct_object_property | para vehículos propulsados exclusivamente con electricidad, [AND] que excluyan el uso de combustibles fósiles, [AND] que cumplan los requisitos técnicos que defina el Ministerio de Transportes y Telecomunicaciones. | T558 T559 T560 | 3 fragment span(s) |
| 26 | direct_object | emisión continua de humo visible negro, gris [OR] azul | T386 T387 | 2 fragment span(s) |
| 31 | direct_object | desarrollo de instrumentos [AND] protocolos [AND] límites máximos permitidos | T390 T391 T392 | 3 fragment span(s) |
| 42 | direct_object | Tabla III-9: Límites máximos de emisión provenientes del sistema de escape en gramos por kilowatt hora (g/kWh) y en gramos por caballos de fuerza al freno hora (g/bhp-h) [OR] Tabla III-10: Límites máximos de emisión provenientes del sistema de escape en gramos por kilowatt hora (g/kWh) | T398 T399 | 2 fragment span(s) |
| 66 | direct_object | el cumplimiento de la calidad de los combustibles lÍquidos [AND] gaseosos | T403 T404 | 2 fragment span(s) |
| 67 | direct_object | la calidad de los combustibles lÍquidos [AND] gaseosos | T405 | 1 fragment span(s); not found: la calidad de los combustibles lÍquidos |
| 68 | direct_object_property | diectamente [OR] mediante laboratorios especialmente contratados para este efecto | T563 | 1 fragment span(s); not found: diectamente |
| 82 | direct_object | de equipos de captura y posterior recuperación de vapor [AND] elementos necesarios para una eficiente operación | T415 T416 | 2 fragment span(s) |
| 85 | direct_object_property | donde se identifiquen tanques de almacenamiento, camiones y estaciones de servicio, [AND] su nivel de actividad y el estado de cumplimiento de la implementación [AND] eficiencia de los sistemas de recuperación de vapores. | T564 T565 T566 | 3 fragment span(s) |
| 86 | direct_object | diagnóstico [AND] rediseño del sistema de fiscalización | T419 T420 | 2 fragment span(s) |
| 97 | attribute_property | existentes [AND] de potencia mayor a 1 MWt y menor a 20 MWt | T205 T206 | 2 fragment span(s) |
| 102 | attribute_property | que utilicen un combustible gaseoso de manera exclusiva y permanente [OR] biomasa no tratada (según define D.S. N° 29, de 2013, de Ministerio del Medio Ambiente) como combustible de manera exclusiva y permanente. | T207 T208 | 2 fragment span(s) |
| 116 | direct_object | modalidad del proceso a ser usado [AND] procedimiento para determinar equivalencia en terminos de emisión por chimenea | T427 | 1 fragment span(s); not found: procedimiento para determinar equivalencia en terminos de emisión por chimenea |
| 118 | attribute_property | nuevas [AND] que no utilicen combustible gaseoso y de potencia menor a 300 kWt | T210 T211 | 2 fragment span(s) |
| 185 | direct_object | estimación de sus emisiones de contaminantes [AND] la metodología utilizada, [AND] la cantidad de emisiones a compensar por contaminante [AND] un anexo con la memoria de cálculo | T454 T455 T456 T457 | 4 fragment span(s) |
| 188 | direct_object | la obligación de compensar emisiones [AND] los montos por los que se deberá realizar | T459 T460 | 2 fragment span(s) |
| 192 | attribute_property | nuevos [AND] que utilicen motores de combustion interna con enecendido por comprensión | T223 | 1 fragment span(s); not found: que utilicen motores de combustion interna con enecendido por comprensión |
| 193 | direct_object | Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h), para desplazamiento volumétrico por cilindro del motor menor a 10 litros. Tabla VI-15 [AND] Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) para desplazamiento volumétrico por cilindro del motor mayor o igual a 10 litros y menor a 30 litros.Tabla VI-16 [AND] Tabla VI-17: Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h) para desplazamiento volumétrico por cilindro del motor mayor o igual a 30 litros | T463 T464 T465 | 3 fragment span(s); not found: y en gramos por caballos de fuerza al freno hora (g/bhp-h), para desplazamiento volumétrico por cilindro del motor menor a 10 litros. Tabla VI-15; Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) para desplazamiento volumétrico por cilindro del motor mayor o igual a 10 litros y menor a 30 litros.Tabla VI-16 |
| 194 | direct_object | Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h), para desplazamiento volumétrico por cilindro del motor menor a 10 litros. Tabla VI-15 [AND] Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) para desplazamiento volumétrico por cilindro del motor mayor o igual a 10 litros y menor a 30 litros.Tabla VI-16 [AND] Tabla VI-17: Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h) para desplazamiento volumétrico por cilindro del motor mayor o igual a 30 litros | T466 T467 | 2 fragment span(s); not found: y en gramos por caballos de fuerza al freno hora (g/bhp-h), para desplazamiento volumétrico por cilindro del motor menor a 10 litros. Tabla VI-15; Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) para desplazamiento volumétrico por cilindro del motor mayor o igual a 10 litros y menor a 30 litros.Tabla VI-16; Tabla VI-17: Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) |
| 204 | attribute_property | que posean método de crianza de camas calientes y que por tanto se asocia a un sistema seco de manejo [OR] que posean sistemas de tratamiento de purines aerobios y/o biodigestores. | T230 T231 | 2 fragment span(s) |
| 207 | direct_object | sistemas de limpieza al interior de los pabellones [OR] alojamiento de los animales | T475 T476 | 2 fragment span(s) |
| 207 | direct_object_property | 1) Sistema pit, o 2) Sistema flushing, o 3) Deep Bedding. | T573 T574 T575 | 3 fragment span(s) |
| 210 | attribute_property | para producción de huevos [AND] que NO posean instalaciones de aves en piso | T233 T234 | 2 fragment span(s) |
| 213 | attribute_property | para producción de huevos [AND] que posean instalaciones de aves en piso | T235 T236 | 2 fragment span(s) |
| 221 | direct_object | calderas de calefacción de uso domiciliario [AND] calefactores [AND] cocinas | T485 T486 T487 | 3 fragment span(s) |
| 228 | direct_object | salamandras [AND] braseros [AND] chimeneas de hogar abierto [AND] calefactores hechizos u otros artefactos similares | T491 T492 T493 T494 | 4 fragment span(s) |
| 239 | direct_object | catastro de parrillas [AND] hornos de barro [AND] carros ambulantes para uso comercial | T501 T502 T503 | 3 fragment span(s) |
| 240 | direct_object | retiro, recambio [AND] chatarrizacion de calefactores | T504 T505 | 2 fragment span(s) |
| 241 | direct_object | calefactores nuevos a leña [AND] pellet de madera | T506 T507 | 2 fragment span(s) |
| 242 | direct_object | calefactores nuevos a leña [AND] pellet de madera | T508 | 1 fragment span(s); not found: calefactores nuevos a leña |
| 274 | direct_object_property | a) Caracterizar las actividades agrícolas asociadas al uso del fuego y definición de alternativas para el manejo de residuos agrícolas y preparación de suelos[and] b) Programa de educación y difusión de buenas prácticas agrícolas, con énfasis en la erradicación del uso del fuego. [and] c) Programa de fiscalización y asistencia dirigido a agricultores, ganaderos y silvicultores, en el que se apoye el uso de alternativas al fuego. | T605 T606 T607 | 3 fragment span(s) |
| 293 | direct_object | programas [AND] material de apoyo pedagogico de educación ambiental | T529 T530 | 2 fragment span(s) |
| 316 | indirect_object | SEREMI del Medio Ambiente [AND] Intendente Regional | T657 T658 | 2 fragment span(s) |
| 352 | direct_object | pronóstico de calidad del aire [AND] evolución condiciones de ventilación de la cuenca [AND] resultados del sistema de pronósticos de calidad del aire | T549 | 1 fragment span(s); not found: evolución condiciones de ventilación de la cuenca; resultados del sistema de pronósticos de calidad del aire |

</details>

## Bracket-stripped cells

Only the explicit (unbracketed) part is tagged.

<details>
<summary>bracket_stripped (79)</summary>

| stmt_no | element | excel_value | tid | note |
|---|---|---|---|---|
| 1 | attribute | [Titulares de] Buses | T1 | only the unbracketed (explicit) part is tagged |
| 7 | attribute | [Titulares de] Buses | T2 | only the unbracketed (explicit) part is tagged |
| 12 | attribute | [Titulares de] Buses | T6 | only the unbracketed (explicit) part is tagged |
| 18 | attribute | [Titulares de] Vehículos | T9 | only the unbracketed (explicit) part is tagged |
| 18 | direct_object | Límites [Tabla III-7: Límites de emisión por cilindrada] | T383 | only the unbracketed (explicit) part is tagged |
| 22 | attribute | [Titulares de] vehículo comercial, transporte de carga y transporte de pasajeros, incluyendo furgones escolares | T12 | only the unbracketed (explicit) part is tagged |
| 24 | direct_object | medida [prohibición de operación del motor de vehículos detenidos por más de 5 minutos. ART 13] | T384 | only the unbracketed (explicit) part is tagged |
| 26 | attribute | [Titulares de] vehículos motorizados de encendido por chispa (ciclo Otto) | T14 | only the unbracketed (explicit) part is tagged |
| 27 | attribute | [Titulares de] vehículos motor diésel | T15 | only the unbracketed (explicit) part is tagged |
| 28 | direct_object | medida [prohibición emisión continua de humo visible negro, gris o azul, excepto vapor de agua (humo blanco), . ART 14] | T388 | only the unbracketed (explicit) part is tagged |
| 34 | attribute | [Titulares de] vehículos motorizados livianos y medianos | T19 | only the unbracketed (explicit) part is tagged |
| 40 | attribute | [Titulares de] maquinaria móvil fuera de ruta | T21 | only the unbracketed (explicit) part is tagged |
| 41 | attribute | [Titulares de] maquinaria móvil fuera de ruta | T22 | only the unbracketed (explicit) part is tagged |
| 42 | attribute | [Titulares de] maquinaria móvil fuera de ruta | T23 | only the unbracketed (explicit) part is tagged |
| 45 | attribute | [Distribuidores/expendedores de] petróleo diésel | T26 | only the unbracketed (explicit) part is tagged |
| 47 | attribute | [Distribuidores/expendedores de] gasolina | T27 | only the unbracketed (explicit) part is tagged |
| 57 | attribute | [Distribuidores/expendedores de] petróleos combustibles | T29 | only the unbracketed (explicit) part is tagged |
| 59 | attribute | [Distribuidores/expendedores de] kerosene | T30 | only the unbracketed (explicit) part is tagged |
| 61 | attribute | [Distribuidores/expendedores de] gas licuado de petróleo | T31 | only the unbracketed (explicit) part is tagged |
| 63 | attribute | [Distribuidores/expendedores de] gas licuado de petróleo | T32 | only the unbracketed (explicit) part is tagged |
| 72 | attribute | [Titulares de] instalaciones de almacenamiento de combustibles liquidos | T35 | only the unbracketed (explicit) part is tagged |
| 75 | attribute | [Titulares de] instalaciones de distribución | T36 | only the unbracketed (explicit) part is tagged |
| 76 | attribute | [Titulares de] equipos de recuperación y/o eliminación de vapores | T37 | only the unbracketed (explicit) part is tagged |
| 79 | attribute | [Titulares de] tanques que almacenen combustibles líquidos | T39 | only the unbracketed (explicit) part is tagged |
| 81 | attribute | [Titulares de] sistemas de recuperación de vapores | T40 | only the unbracketed (explicit) part is tagged |
| 82 | attribute | [Titulares de] camiones tanques | T41 | only the unbracketed (explicit) part is tagged |
| 91 | attribute | [Titulares de] fuentes estacionarias | T45 | only the unbracketed (explicit) part is tagged |
| 92 | attribute | [Titulares de] hornos panaderos | T46 | only the unbracketed (explicit) part is tagged |
| 93 | attribute | [Titulares de] calderas | T47 | only the unbracketed (explicit) part is tagged |
| 94 | attribute | [Titulares de] calderas | T48 | only the unbracketed (explicit) part is tagged |
| 97 | attribute | [Titulares de] calderas | T49 | only the unbracketed (explicit) part is tagged |
| 101 | attribute | [Titulares de] fuentes estacionarias | T51 | only the unbracketed (explicit) part is tagged |
| 102 | attribute | [Titulares de] calderas | T52 | only the unbracketed (explicit) part is tagged |
| 103 | attribute | [Titulares de] fuentes estacionarias | T53 | only the unbracketed (explicit) part is tagged |
| 106 | attribute | [Titulares de] fuentes estacionarias | T54 | only the unbracketed (explicit) part is tagged |
| 110 | attribute | [Titulares de] fuentes estacionarias | T56 | only the unbracketed (explicit) part is tagged |
| 114 | attribute | [Titulares de] fuentes estacionarias | T57 | only the unbracketed (explicit) part is tagged |
| 118 | attribute | [Titulares de] calderas | T58 | only the unbracketed (explicit) part is tagged |
| 119 | attribute | [Titulares de] fuentes estacionarias emisoras | T59 | only the unbracketed (explicit) part is tagged |
| 121 | attribute | [Titulares de] las calderas | T60 | only the unbracketed (explicit) part is tagged |
| 122 | attribute | [Titulares de] las calderas | T60 | only the unbracketed (explicit) part is tagged |
| 130 | attribute | [Titulares de] fuentes estacionarias | T64 | only the unbracketed (explicit) part is tagged |
| 131 | attribute | [Titulares de] calderas y procesos con combustión | T65 | only the unbracketed (explicit) part is tagged |
| 132 | attribute | [Titulares de] calderas y procesos con combustión | T66 | only the unbracketed (explicit) part is tagged |
| 136 | attribute | titulares de las fuentes [estacionarias] | T68 | only the unbracketed (explicit) part is tagged |
| 137 | attribute | [Titulares de] fuentes [estacionarias] | T69 | only the unbracketed (explicit) part is tagged |
| 138 | attribute | [Titulares de] fuentes [estacionarias] | T70 | only the unbracketed (explicit) part is tagged |
| 139 | attribute | [Titulares de] calderas y procesos con combustión | T71 | only the unbracketed (explicit) part is tagged |
| 146 | attribute | Superintendencia [del Medio Ambiente] | T73 | only the unbracketed (explicit) part is tagged |
| 147 | direct_object | obligacion [alineación sistema monitoreo e informacion] | T440 | only the unbracketed (explicit) part is tagged |
| 157 | attribute | [Titulares de] grandes establecimientos | T75 | only the unbracketed (explicit) part is tagged |
| 158 | attribute | [Titulares de] grandes establecimientos | T76 | only the unbracketed (explicit) part is tagged |
| 159 | attribute | [Titulares de] grandes establecimientos | T77 | only the unbracketed (explicit) part is tagged |
| 176 | attribute | [Titulares de] fuentes | T85 | only the unbracketed (explicit) part is tagged |
| 177 | attribute | [Titulares de] fuentes | T85 | only the unbracketed (explicit) part is tagged |
| 178 | attribute | [Titulares de] fuentes | T85 | only the unbracketed (explicit) part is tagged |
| 179 | attribute | [Titulares de] fuentes | T85 | only the unbracketed (explicit) part is tagged |
| 182 | attribute | [Titulares de] establecimientos que no pertenecen al listado de grandes establecimientos existentes | T86 | only the unbracketed (explicit) part is tagged |
| 192 | attribute | [Titulares de] grupos electrógenos | T90 | only the unbracketed (explicit) part is tagged |
| 193 | attribute | [Titulares de] grupos electrógenos | T91 | only the unbracketed (explicit) part is tagged |
| 194 | attribute | [Titulares de] grupos electrógenos | T92 | only the unbracketed (explicit) part is tagged |
| 199 | attribute | [Titulares de] grupos electrógenos | T95 | only the unbracketed (explicit) part is tagged |
| 204 | attribute | [Titulares de] planteles de porcinos | T96 | only the unbracketed (explicit) part is tagged |
| 204 | direct_object | medida [reducciones amoniaco ART 70] | T474 | only the unbracketed (explicit) part is tagged |
| 208 | attribute | [Titulares de] planteles de porcinos | T98 | only the unbracketed (explicit) part is tagged |
| 209 | attribute | [Titulares de] planteles de aves de corral | T99 | only the unbracketed (explicit) part is tagged |
| 210 | attribute | [Titulares de] planteles de aves de corral | T100 | only the unbracketed (explicit) part is tagged |
| 213 | attribute | [Titulares de] planteles de aves de corral | T101 | only the unbracketed (explicit) part is tagged |
| 216 | attribute | [Titulares de] planteles de aves de corral | T102 | only the unbracketed (explicit) part is tagged |
| 219 | attribute | [Titulares de] planteles de aves de corral | T103 | only the unbracketed (explicit) part is tagged |
| 224 | attribute | [Usuarios de] calefactores | T106 | only the unbracketed (explicit) part is tagged |
| 231 | attribute | [Titulares de] hoteles u otra clase de hospedajes | T110 | only the unbracketed (explicit) part is tagged |
| 232 | attribute | [Usuarios de] calefactores | T111 | only the unbracketed (explicit) part is tagged |
| 235 | attribute | [Usuarios de] calefactores | T113 | only the unbracketed (explicit) part is tagged |
| 242 | attribute | [Comercializadores de] calefactores | T118 | only the unbracketed (explicit) part is tagged |
| 243 | attribute | [Comercializadores de] calefactores | T119 | only the unbracketed (explicit) part is tagged |
| 248 | attribute | [Comercializadores de] leña | T124 | only the unbracketed (explicit) part is tagged |
| 321 | attribute | [Titulares de] viviendas | T164 | only the unbracketed (explicit) part is tagged |
| 325 | attribute | [Titulares de] calefactores de uso residencial | T166 | only the unbracketed (explicit) part is tagged |

</details>

## Spans extended to the end of a word

The Excel cell stopped mid-word.

<details>
<summary>snapped (4)</summary>

| stmt_no | element | excel_value | tid | note |
|---|---|---|---|---|
| 13 | attribute | El Ministerio de Transportes y Telecomunicaciones en conjunto con el Ministerio del Medio Ambient | T7 | extended to word end: 'Ministerio de Transportes y Telecomunicaciones en conjunto con el Ministerio del Medio Ambiente' |
| 70 | direct_object | límite del contenido de azufre del petróleo diése | T407 | extended to word end: 'límite del contenido de azufre del petróleo diésel' |
| 163 | deontic | podrá | T317 | extended to word end: 'podrán' |
| 287 | attribute | El Ministerio del Medio Ambiente y el Ministerio de Transportes y Telecomunicacione | T147 | extended to word end: 'Ministerio del Medio Ambiente y el Ministerio de Transportes y Telecomunicaciones' |

</details>

## Several occurrences in the paragraph

The one closest to the anchor span was used; check in INCEpTION.

<details>
<summary>ambiguous (36)</summary>

| stmt_no | element | excel_value | tid | note |
|---|---|---|---|---|
| 18 | direct_object | Límites [Tabla III-7: Límites de emisión por cilindrada] | T383 | 2 occurrences; picked the one closest to the anchor |
| 21 | attribute | Ministerio de Transportes y Telecomunicaciones | T11 | 2 occurrences; picked the one closest to the anchor |
| 47 | attribute | [Distribuidores/expendedores de] gasolina | T27 | 2 occurrences; picked the one closest to the anchor |
| 57 | attribute | [Distribuidores/expendedores de] petróleos combustibles | T29 | 2 occurrences; picked the one closest to the anchor |
| 59 | attribute | [Distribuidores/expendedores de] kerosene | T30 | 2 occurrences; picked the one closest to the anchor |
| 61 | attribute | [Distribuidores/expendedores de] gas licuado de petróleo | T31 | 2 occurrences; picked the one closest to the anchor |
| 61 | attribute_property | de uso vehicular | T198 | 2 occurrences; picked the one closest to the anchor |
| 63 | attribute | [Distribuidores/expendedores de] gas licuado de petróleo | T32 | 2 occurrences; picked the one closest to the anchor |
| 63 | attribute_property | de uso doméstico, industrial y comercial | T199 | 2 occurrences; picked the one closest to the anchor |
| 91 | attribute | [Titulares de] fuentes estacionarias | T45 | 2 occurrences; picked the one closest to the anchor |
| 101 | attribute | [Titulares de] fuentes estacionarias | T51 | 2 occurrences; picked the one closest to the anchor |
| 102 | attribute | [Titulares de] calderas | T52 | 2 occurrences; picked the one closest to the anchor |
| 110 | attribute | [Titulares de] fuentes estacionarias | T56 | 2 occurrences; picked the one closest to the anchor |
| 114 | attribute | [Titulares de] fuentes estacionarias | T57 | 2 occurrences; picked the one closest to the anchor |
| 120 | direct_object | análisis | T431 | 2 occurrences; picked the one closest to the anchor |
| 139 | direct_object | sistema de monitoreo continuo | T438 | 2 occurrences; picked the one closest to the anchor |
| 157 | attribute | [Titulares de] grandes establecimientos | T75 | 2 occurrences; picked the one closest to the anchor |
| 157 | attribute_property | existentes | T219 | 3 occurrences; picked the one closest to the anchor |
| 158 | attribute | [Titulares de] grandes establecimientos | T76 | 3 occurrences; picked the one closest to the anchor |
| 176 | attribute | [Titulares de] fuentes | T85 | 3 occurrences; picked the one closest to the anchor |
| 176 | direct_object | emisiones | T451 | 3 occurrences; picked the one closest to the anchor |
| 177 | attribute | [Titulares de] fuentes | T85 | 2 occurrences; picked the one closest to the anchor |
| 178 | attribute | [Titulares de] fuentes | T85 | 2 occurrences; picked the one closest to the anchor |
| 179 | attribute | [Titulares de] fuentes | T85 | 2 occurrences; picked the one closest to the anchor |
| 184 | deontic | deberán | T324 | 2 occurrences; picked the one closest to the anchor |
| 193 | attribute | [Titulares de] grupos electrógenos | T91 | 4 occurrences; picked the one closest to the anchor |
| 193 | direct_object | Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h), para desplazamiento volumétrico por cilindro del motor menor a 10 litros. Tabla VI-15 [AND] Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) para desplazamiento volumétrico por cilindro del motor mayor o igual a 10 litros y menor a 30 litros.Tabla VI-16 [AND] Tabla VI-17: Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h) para desplazamiento volumétrico por cilindro del motor mayor o igual a 30 litros | T463 | 3 occurrences; picked the one closest to the anchor |
| 194 | attribute | [Titulares de] grupos electrógenos | T92 | 4 occurrences; picked the one closest to the anchor |
| 194 | direct_object | Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h), para desplazamiento volumétrico por cilindro del motor menor a 10 litros. Tabla VI-15 [AND] Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) para desplazamiento volumétrico por cilindro del motor mayor o igual a 10 litros y menor a 30 litros.Tabla VI-16 [AND] Tabla VI-17: Límites máximos de emisión para grupos electrógenos en gramos por kilowatt hora (g/kWh) [AND] y en gramos por caballos de fuerza al freno hora (g/bhp-h) para desplazamiento volumétrico por cilindro del motor mayor o igual a 30 litros | T466 | 3 occurrences; picked the one closest to the anchor |
| 204 | direct_object | medida [reducciones amoniaco ART 70] | T474 | 2 occurrences; picked the one closest to the anchor |
| 208 | attribute | [Titulares de] planteles de porcinos | T98 | 2 occurrences; picked the one closest to the anchor |
| 248 | attribute | [Comercializadores de] leña | T124 | 2 occurrences; picked the one closest to the anchor |
| 253 | attribute | Ministerio de Vivienda y Urbanismo | T128 | 2 occurrences; picked the one closest to the anchor |
| 258 | direct_object | resultados del estudio | T517 | 2 occurrences; picked the one closest to the anchor |
| 320 | attribute | Ministerio de Transportes y Telecomunicaciones | T163 | 2 occurrences; picked the one closest to the anchor |
| 323 | attribute | Ministerio de Transportes y Telecomunicaciones | T165 | 2 occurrences; picked the one closest to the anchor |

</details>

## Orphan properties

Property spans that are literal while their head (Attribute / DirectObject / IndirectObject) is not. The span is kept; it just has no HasProperty relation.

<details>
<summary>orphan properties (36)</summary>

| stmt_no | element | excel_value | tid |
|---|---|---|---|
| 13 | direct_object_property | que considere una restricción al ingreso de vehículos pesados con antigüedad superior a 12 años. | T555 |
| 19 | direct_object_property | parque vehicular | T557 |
| 21 | direct_object_property | para vehículos propulsados exclusivamente con electricidad, [AND] que excluyan el uso de combustibles fósiles, [AND] que cumplan los requisitos técnicos que defina el Ministerio de Transportes y Telecomunicaciones. | T558 T559 T560 |
| 32 | direct_object_property | para establecer la norma Euro 6 y la norma EPA equivalente, a partir de septiembre del 2020, para los vehículos que ingresen al parque vehicular | T561 |
| 68 | direct_object_property | diectamente [OR] mediante laboratorios especialmente contratados para este efecto | T563 |
| 84 | attribute_property | que operen en la Región Metropolitana de Santiago | T204 |
| 108 | direct_object_property | de acuerdo a registros y/o mediciones oficiales efectuados con posterioridad a la entrada en vigencia de ese Decreto. | T567 |
| 122 | direct_object_property | que indique que la caldera cumple lo establecido en el presente Decreto. | T568 |
| 144 | attribute_property | reguladas por el D.S. N°13, de 2011, del Ministerio del Medio Ambiente. | T218 |
| 181 | direct_object_property | a las anteriores que forman parte del proyecto | T570 |
| 195 | attribute_property | de desplazamiento volumétrico por cilindro del motor menor a 30 litros | T226 |
| 202 | attribute_property | que cuente con planteles en la Región Metropolitana de engorda, crianza, reproductoras, o bien del tipo destete-venta | T229 |
| 205 | direct_object_property | incluirá una línea base de emisiones y una estimación de la reducción de emisiones | T572 |
| 207 | attribute_property | nuevos | T232 |
| 209 | direct_object_property | de las aves al interior y exterior de los planteles | T577 |
| 212 | direct_object_property | acumulado al exterior del galpón y dentro del perímetro del plantel. | T578 |
| 215 | direct_object_property | acumulado al exterior del galpón y dentro del perímetro del plantel. | T579 |
| 218 | direct_object_property | acumulado al exterior del galpón y dentro del perímetro del plantel. | T580 |
| 257 | direct_object_property | en la Región Metropolitana de Santiago. | T595 |
| 259 | direct_object_property | en la Región Metropolitana de Santiago. | T597 |
| 261 | direct_object_property | en los programas de vivienda | T599 |
| 262 | direct_object_property | para equipos de calefacción que utilicen gas o kerosene | T600 |
| 273 | direct_object_property | generando alternativas a dicha práctica, | T604 |
| 274 | direct_object_property | a) Caracterizar las actividades agrícolas asociadas al uso del fuego y definición de alternativas para el manejo de residuos agrícolas y preparación de suelos[and] b) Programa de educación y difusión de buenas prácticas agrícolas, con énfasis en la erradicación del uso del fuego. [and] c) Programa de fiscalización y asistencia dirigido a agricultores, ganaderos y silvicultores, en el que se apoye el uso de alternativas al fuego. | T605 T606 T607 |
| 277 | direct_object_property | habilitación prioritaria de áreas verdes y espacios públicos en aquellas comunas más deficitarias en este tipo de áreas y espacios | T609 |
| 280 | direct_object_property | incluyendo su ubicación referenciadas geográficamente, | T610 |
| 285 | direct_object_property | cuyo objetivo principal será mejorar la integración modal y la experiencia de transbordos en el sistema, con nueva infraestructura especializada, así como asegurar el acceso a los sistemas de transporte público. | T611 |
| 289 | direct_object_property | en el marco de la planificacion e implementación del proyecto ZVTS | T613 |
| 301 | direct_object_property | referidos a temáticas de calidad del aire y descontaminación atmosférica, | T615 |
| 309 | direct_object_property | entendido como el conjunto de acciones orientadas a la adecuada implementación de las medidas del Plan Operacional de GEC, | T617 |
| 318 | direct_object_property | a la aplicación de esta medida. | T618 |
| 324 | direct_object_property | a la aplicación de esta medida. | T618 |
| 327 | direct_object_property | abordando objetivos de aprendizaje que impliquen menor desplazamiento, idealmente realizándolas bajo techo | T620 |
| 333 | direct_object_property | a la aplicación de esta medida | T621 |
| 337 | direct_object_property | abordando objetivos de aprendizaje que impliquen menor desplazamiento, idealmente realizándolas bajo techo. | T623 |
| 343 | direct_object_property | la aplicación de esta medida. | T624 |

</details>

## Overlapping spans

Pairs of T lines whose character ranges overlap. Legal in brat and in INCEpTION (layer overlap = any), but flat BIO NER can hold only one, so review these in INCEpTION.

