<script lang="ts">
  import { t } from '../lib/i18n.svelte'

  const d = $derived(t().legal)
</script>

<!-- Textes statiques des dictionnaires (aucune saisie utilisateur) : {@html} pour <strong> et <code>. -->
<div class="narrow stack">
  <h1>{d.title}</h1>
  {#each d.sections as s (s.h)}
    <h2>{s.h}</h2>
    {#each s.p as p (p)}<p>{@html p}</p>{/each}
  {/each}

  <h2>{d.modelsTitle}</h2>
  <ul>
    {#each d.models as m (m)}<li>{m}</li>{/each}
  </ul>
  <p class="muted small">{d.disclaimer}</p>
  <p><a href="/">{d.back}</a></p>
</div>
