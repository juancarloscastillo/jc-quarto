# Referencias: de Zotero al sitio web

Esta carpeta genera las secciones **Publicaciones**, **Presentaciones** y
**Tesis** del sitio. Cada referencia es un post de Quarto
(`<sección>/posts/*.qmd`) creado automáticamente a partir de Zotero.

## Flujo actual (desde diciembre de 2026)

Las referencias se leen directamente desde la **Zotero Web API**, en una GitHub
Action que corre todos los días. Ya no se usan los `.bib` que Better BibTeX
exportaba al computador local.

```
Zotero (grupo "jc-academic")          GitHub Action diaria
  ├─ publications   ──┐               (.github/workflows/zotero-sync.yml)
  ├─ presentations  ──┼─ Web API ──►  1. fetch_zotero.py   → .bib temporales
  └─ thesis         ──┘               2. bibtex2quarto.R   → posts/*.qmd
                                      3. quarto render     → docs/
                                      4. commit en main    → GitHub Pages
```

1. **`fetch_zotero.py`** descarga las tres colecciones del grupo de Zotero
   *jc-academic* (ID 5921611) y escribe `<sección>/<sección>.bib`, con el mismo
   formato que producía Better BibTeX.
2. **`bibtex2quarto.R`** borra y vuelve a crear todos los posts a partir de esos
   `.bib`. Así, una referencia borrada en Zotero también desaparece del sitio.
3. Si algún post cambió, la Action renderiza `references/` y la portada
   (`index.qmd`), y hace commit de `references/` y `docs/` en `main`.
4. GitHub Pages publica `docs/`.

Si nada cambió en Zotero, la Action termina sin hacer commit.

### En la práctica

- **Agregar o editar una referencia**: hacerlo en Zotero, dentro de la colección
  que corresponde del grupo *jc-academic*. Zotero debe estar sincronizado con
  zotero.org. A más tardar al día siguiente (07:00, hora de Chile) aparece en
  el sitio.
- **Publicar de inmediato**: en GitHub, *Actions → Sincronizar referencias
  desde Zotero → Run workflow*. La opción *force* regenera y renderiza aunque
  no haya cambios.
- **Traer los cambios al computador**: `git pull`. Conviene hacerlo antes de
  renderizar el sitio en local, porque la Action también escribe en `docs/`.
- **Generar los posts en local** (para probar, sin la Action):

  ```bash
  python3 references/fetch_zotero.py
  Rscript -e 'source("references/bibtex2quarto.R")'
  ```

### Campos de Zotero que usa el sitio

- **Extra**: se escribe en el post tal como está. Los links con ícono
  (`- icon: … web: …`) y los campos `url_pdf`, `url_slides`, `url_video`,
  `url_poster`, `url_preprint`, `url_dataset` y `url_project` se convierten en
  botones del post. El resto del texto (por ejemplo `# Resumen`) va al cuerpo
  del post. Igual que con Better BibTeX, líneas como `Number: 11`,
  `Volume: 3` o `Citation Key: …` se leen como datos de la referencia y no
  aparecen en el texto.
- **Fecha**: conviene escribirla como `2023-08` o `2023-08-15`. El script
  también entiende formatos como "Agosto 2023", "Dic 2026" o "09/2025".
- **DOI**: solo el identificador (`10.1027/…`), sin `https://doi.org/`.
- **Título**: se muestra tal como está guardado en Zotero, y de él sale el
  nombre del archivo del post. Si cambia el título, cambia el nombre del
  archivo y la URL del post.

## Qué cambió respecto del flujo anterior

| Antes | Ahora |
|---|---|
| Better BibTeX exportaba automáticamente `publications.bib`, `presentations.bib` y `thesis.bib` al computador (vía Dropbox) | Los `.bib` se generan en cada corrida de la Action desde la Web API y **no se versionan** (están en `.gitignore`) |
| Se corría `bibtex2quarto.R` a mano, se renderizaba y se hacía push | La Action lo hace todos los días |
| Títulos en *Title Case* (los convertía Better BibTeX) | Títulos tal como están en Zotero (en general *sentence case*) |

Para adaptar el script a lo que entrega la API se hicieron estos ajustes:

- `fetch_zotero.py` pone el Extra en `annotation`, como Better BibTeX. El
  exportador estándar de Zotero lo pone en `note` y pierde las líneas en
  blanco. También interpreta las fechas en español y convierte `{\textless}`,
  `{\textgreater}` y `{\textbar}` en `<`, `>` y `|`.
- `bibtex2quarto.R` quita las llaves de protección de BibTeX (`{Ley}`), junta
  en una línea los títulos y abstracts que traen saltos de línea, y limpia los
  DOI guardados como URL completa.

**Recomendación**: desactivar en Zotero el auto-export de Better BibTeX hacia
esta carpeta (*Settings → Better BibTeX → Automatic export*). Ya no se usa, y
aunque git ignora esos archivos, sobrescribiría los `.bib` temporales de una
prueba en local.

## Archivos

| Archivo | Qué es |
|---|---|
| `fetch_zotero.py` | Descarga desde Zotero y escribe los `.bib` (IDs del grupo y de las colecciones al inicio del archivo) |
| `bibtex2quarto.R` | Convierte cada `.bib` en posts de Quarto |
| `<sección>/index.qmd` | Página de listado de cada sección |
| `<sección>/posts/*.qmd` | Posts generados: **no editarlos a mano**, porque se sobrescriben en cada corrida |
| `../.github/workflows/zotero-sync.yml` | La GitHub Action (usa el secret `ZOTERO_API_KEY`) |
