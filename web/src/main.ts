import { mount } from 'svelte'
import '@fontsource/newsreader/latin-500.css'
import '@fontsource/newsreader/latin-600.css'
import '@fontsource/ibm-plex-sans/latin-400.css'
import '@fontsource/ibm-plex-sans/latin-500.css'
import '@fontsource/ibm-plex-sans/latin-600.css'
import './app.css'
import App from './App.svelte'

mount(App, { target: document.getElementById('app')! })

// Service worker (comme flair) : jamais en dev ; nouvelle version activée tout de suite puis rechargement.
if ('serviceWorker' in navigator && import.meta.env.PROD) {
  let reloading = false
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!reloading && navigator.serviceWorker.controller) {
      reloading = true
      location.reload()
    }
  })
  navigator.serviceWorker.register('/sw.js')
}
