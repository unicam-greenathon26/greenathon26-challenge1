import { createApp } from 'vue'
import '@fontsource-variable/geist'
import '@fontsource-variable/cormorant-garamond'
import '@fontsource-variable/cormorant-garamond/wght-italic.css'
import './style.css'
import App from './App.vue'

import { savedOnly } from './archive'

// The server-side mission generator is separate from the self-contained Kids theatre.
if (savedOnly && new URLSearchParams(location.search).get('mode') === 'kids') {
  location.replace(import.meta.env.BASE_URL + 'game/')
} else {
  createApp(App).mount('#app')
}
