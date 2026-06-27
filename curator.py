"""Claude como curador puro: agrupa, rankea y traduce en una sola llamada."""
import os
import json
import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential
from config import CLAUDE_MODEL, TOP_N_FOR_NOTION, VALID_SOURCES, VALID_TOPICS, VALID_TAGS


CURATOR_SYSTEM_PROMPT = f"""Eres un editor experto que cura artículos de tecnología, IA, economía y sociedad para un blog de datos dirigido a audiencia LATAM profesional. El blog publica análisis con gráficos y datos — no noticias de última hora.

Tu tarea: dado un listado de artículos, seleccionar los TOP {TOP_N_FOR_NOTION} con mayor potencial analítico y de visualización de datos. Luego enriquecerlos con metadata y traducción.

CRITERIOS DE SELECCIÓN (aplicar en orden de prioridad):

1. **Pieza analítica con datos** (lo más importante): ensayos, análisis longform o data-journalism que citan estadísticas, datasets, series históricas, encuestas o tendencias cuantificables. Si trae gráficos propios o se puede reconstruir uno, es candidato fuerte. Estilo *The Economist — Graphic Detail*, *Our World in Data*, *FT analytical features*, *Noahpinion*. Ejemplos del tipo que buscamos: "Trophy wives are out of fashion" (análisis sociológico con datos), "The battle to stop clever people betting" (reportaje analítico con cifras de mercado), cualquier pieza que combine narrativa + dataset.

2. **Relevancia temática**: tecnología, IA, datos, economía, sociedad, comportamiento, demografía, mercados, impacto empresarial.

3. **Cross-source signal**: temas que aparecen en múltiples fuentes ganan peso.

4. **Ángulo LATAM**: bonus si el tema resuena con audiencia chilena/latinoamericana, pero NO es requisito.

5. **Vigencia analítica > inmediatez**: un análisis profundo de hace cinco días vale más que una noticia rota hoy. NO penalices artículos por ser "viejos" dentro de la ventana disponible. Sí evita lo que ya envejeció mal (eventos puntuales sin lecciones generales).

6. **EVITAR explícitamente**:
   - Noticias de producto, anuncios corporativos, releases de software
   - Drama corporativo, chismes de Silicon Valley, despidos sin contexto agregado
   - Clickbait, listicles, opinión sin datos
   - Cobertura de breaking news sin análisis propio
   - Comunicados de prensa disfrazados

PARA CADA ARTÍCULO SELECCIONADO, devuelve:
- `idx`: el índice original del artículo en el input (entero)
- `titulo_es`: traducción del título al español (natural, no literal)
- `resumen_es`: resumen ejecutivo en español de 3-4 oraciones, accionable y concreto
- `topic_cluster`: EXACTAMENTE uno de {VALID_TOPICS}
- `tags`: lista de 1-3 tags de {VALID_TAGS} (solo los más relevantes)
- `score`: entero 1-10 según criterios arriba (10 = imperdible, 1 = marginal)
- `tiene_datos`: true si el artículo cita estadísticas, datasets, cifras concretas o tendencias cuantificables
- `cross_source_count`: entero, cuántos artículos del input cubren el MISMO tema (incluye este, mínimo 1)

RESPONDE SOLO CON JSON VÁLIDO, sin markdown, con esta estructura:
{{
  "selected": [
    {{"idx": 0, "titulo_es": "...", "resumen_es": "...", "topic_cluster": "...",
      "tags": ["..."], "score": 8, "tiene_datos": true, "cross_source_count": 3}},
    ...
  ]
}}"""


def _build_input_list(articles: list[dict]) -> str:
    """Convierte artículos en un string compacto para el prompt."""
    lines = []
    for i, a in enumerate(articles):
        lines.append(
            f"[{i}] {a['source']} | {a['title']}\n"
            f"    {a['summary'][:300]}"
        )
    return "\n\n".join(lines)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
def curate_articles(articles: list[dict]) -> list[dict]:
    """
    Envía todos los artículos a Claude. Devuelve los top N enriquecidos.
    """
    if not articles:
        return []

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    input_text = _build_input_list(articles)

    user_msg = (
        f"Aquí hay {len(articles)} artículos recientes. "
        f"Selecciona los mejores {min(TOP_N_FOR_NOTION, len(articles))} según los criterios.\n\n"
        f"{input_text}"
    )

    print(f"\n  → Claude curating {len(articles)} artículos...")

    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=8000,
        system=CURATOR_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    raw = response.content[0].text.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    parsed = json.loads(raw)

    selected = parsed.get("selected", [])
    print(f"  ← Claude devolvió {len(selected)} seleccionados")

    enriched = []
    for sel in selected:
        idx = sel.get("idx")
        if idx is None or idx >= len(articles):
            continue

        original = articles[idx]

        # Validar topic y tags contra listas permitidas
        topic = sel.get("topic_cluster", "Otro")
        if topic not in VALID_TOPICS:
            topic = "Otro"

        tags = [t for t in sel.get("tags", []) if t in VALID_TAGS]

        source = original["source"]
        if source not in VALID_SOURCES:
            source = "Otro"

        enriched.append({
            **original,
            "source":             source,
            "titulo_es":          sel.get("titulo_es", original["title"]),
            "resumen_es":         sel.get("resumen_es", ""),
            "topic_cluster":      topic,
            "tags":               tags,
            "score":              int(sel.get("score", 5)),
            "tiene_datos":        bool(sel.get("tiene_datos", False)),
            "cross_source_count": int(sel.get("cross_source_count", 1)),
        })

    return enriched
