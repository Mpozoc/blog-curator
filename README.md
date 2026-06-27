# Blog Curator — Pipeline 1

Pipeline semanal que lee RSS editoriales, Hacker News y Reddit, usa Claude para curar los mejores artículos para un blog de datos, los traduce al español y los escribe a Notion para revisión manual.

## Arquitectura

```
Lunes 7:00 AM (launchd)
    │
    ├─ RSS (MIT TR, Noahpinion, Import AI, The Verge, Ars Technica, IEEE, OWID, arXiv)
    ├─ Hacker News (top stories, score ≥ 200)
    └─ Reddit (r/MachineLearning + r/technology, top semanal)
         │
         ▼
    Deduplicación por URL
         │
         ▼
    Claude Sonnet 4.5 (curador puro)
      · selecciona top 20
      · traduce título y resumen al español
      · asigna topic, tags, score 1-10
      · detecta si tiene datos/estadísticas
      · cuenta cross-source
         │
         ▼
    Notion database "Blog Pipeline — Curación de artículos"
      · filtra duplicados por URL (idempotente)
      · tú revisas en la vista "Por revisar — top score"
```

## Setup inicial (una sola vez)

### 1. Obtén tus tokens

**Claude API key:**
- https://console.anthropic.com/ → Settings → API Keys → Create

**Notion Integration Token:**
- https://www.notion.so/my-integrations → **+ New integration**
- Tipo: Internal · Associated workspace: el tuyo
- Copia el **Internal Integration Secret**
- Ve a la database *Blog Pipeline — Curación de artículos*
- Click **···** (esquina superior) → **Connections** → agrega tu integración

### 2. Instala

```bash
cd ~/blog_curator
chmod +x setup.sh
./setup.sh          # crea venv, instala deps, genera .env
# edita .env con tus tokens
./setup.sh          # segunda vez: instala el launchd semanal
```

### 3. Prueba

```bash
source venv/bin/activate
python pipeline1.py
```

Debería leer ~80-150 artículos, filtrar a ~20 curados, y escribirlos a Notion.

## Uso cotidiano

Cada lunes a las 7 AM el pipeline corre solo. Abres Notion y revisas la vista **"Por revisar — top score"**. Los artículos aparecen ordenados por score.

### Flujo de revisión en Notion:

1. Abres la database, vista "Por revisar — top score"
2. Lees el título ES + resumen ES
3. Si te interesa: cambias estado a `In progress` y agregas notas
4. Si quieres publicar sobre él: cambias a `Seleccionado` (luego Pipeline 2 lo recoge)
5. Si no te interesa: lo archivas (o simplemente ignoras)

### Vistas disponibles:

- **Por revisar — top score** — tu home semanal, filtrada por `Not started`
- **Board por topic** — kanban visual agrupado por cluster temático
- **Candidatos con datos** — solo artículos con `Tiene datos = true`

## Costos estimados

- Claude API: ~$0.05-0.15 por corrida semanal (una llamada con 150 artículos)
- Notion: gratis (plan personal)
- **Total: menos de $1/mes**

## Ajustes comunes

`config.py` tiene toda la configuración relevante:

- `RSS_FEEDS` — agrega/quita fuentes RSS
- `HN_MIN_SCORE` — sube a 300 si hay mucho ruido
- `MAX_AGE_DAYS` — cambia la ventana temporal
- `TOP_N_FOR_NOTION` — cuántos artículos llegan a Notion
- `CLAUDE_MODEL` — cambiar a Haiku si quieres costo menor

## Desactivar temporalmente

```bash
launchctl unload ~/Library/LaunchAgents/com.manuel.blog-curator.plist
```

## Logs

```bash
tail -f logs/pipeline.log          # stdout
tail -f logs/pipeline_error.log    # errores
```
