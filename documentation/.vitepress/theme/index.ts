import DefaultTheme from 'vitepress/theme'
import { inBrowser, withBase } from 'vitepress'
import type { Theme } from 'vitepress'
import { h } from 'vue'
import SiteFooter from './SiteFooter.vue'
import './custom.css'
import redirects from '../redirects.json'

// Extend the VitePress default theme with the pytest-agent-bdd house skin.
// Keeping the default theme (rather than forking it) means the brand lives
// entirely in custom.css and survives VitePress upgrades. Slot:
//   layout-bottom — two-part site footer (SiteFooter)
//
// redirects.json maps old page paths and old anchors to their new location.
// A static site cannot send HTTP redirects, so on a route change the browser
// replaces old URLs with the mapped target. This keeps links published before
// the documentation flattening working.
const moved: Record<string, string> = redirects

function followMovedPage(): void {
  const base = withBase('/').replace(/\/$/, '')
  const path = window.location.pathname.replace(/\.html$/, '')
  const page = path.startsWith(base) ? path.slice(base.length) : path
  const key = page.replace(/^\//, '').replace(/\/$/, '')
  const hash = decodeURIComponent(window.location.hash.slice(1))
  // An explicit "old page#old anchor" mapping wins over the plain page mapping.
  const specific = hash ? moved[`${key}#${hash}`] : undefined
  if (specific) {
    window.location.replace(withBase(`/${specific}`))
    return
  }
  const target = moved[key]
  if (target) {
    // Keep the hash when the anchor still exists on the new page.
    const suffix = hash && !target.includes('#') ? `#${hash}` : ''
    window.location.replace(withBase(`/${target}${suffix}`))
  }
}

export default {
  extends: DefaultTheme,
  enhanceApp({ router }) {
    if (!inBrowser) return
    router.onAfterRouteChange = () => {
      setTimeout(followMovedPage, 100)
    }
  },
  Layout() {
    return h(DefaultTheme.Layout, null, {
      'layout-bottom': () => h(SiteFooter),
    })
  },
} satisfies Theme
