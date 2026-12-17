<script lang="ts">
  import { t } from '../lib/i18n.svelte'
</script>

<div class="narrow stack">
  <h1>{t().notFound.title}</h1>
  <p><a href="/">{t().notFound.back}</a></p>
</div>
