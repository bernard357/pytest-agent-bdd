import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'
import sidebar from './sidebar.json'

// https://vitepress.dev/reference/site-config
//
// The site is built from documentation/. documentation/reference.md is generated from the
// docstrings by scripts/generate_reference.py before the build.
export default withMermaid(
  defineConfig({
    title: 'pytest-agent-bdd',
    description:
      'Human-owned behavioral contracts for AI agents in Gherkin, run by pytest in CI.',
    // Served from the project Pages URL bernard357.github.io/pytest-agent-bdd/.
    base: '/pytest-agent-bdd/',
    lang: 'en-US',
    cleanUrls: true,
    lastUpdated: true,
    // Include fragments, if any, are never pages.
    srcExclude: ['_*.md'],
    // Pre-bundle Mermaid's CommonJS dependencies so the Vite dev server
    // resolves their ESM interop; without this the dev page can render blank.
    vite: {
      optimizeDeps: {
        include: ['mermaid', 'dayjs', 'fastdom', 'cytoscape'],
      },
    },
    themeConfig: {
      editLink: {
        pattern:
          'https://github.com/bernard357/pytest-agent-bdd/edit/main/documentation/:path',
        text: 'Edit this page on GitHub',
      },
      sidebar,
      search: {
        provider: 'local',
      },
      // Icons only in the top right; ariaLabel doubles as the hover tooltip
      // (see custom.css). Both names resolve to the bundled simple-icons set.
      socialLinks: [
        {
          icon: 'pypi',
          link: 'https://pypi.org/project/pytest-agent-bdd/',
          ariaLabel: 'PyPI',
        },
        {
          icon: 'github',
          link: 'https://github.com/bernard357/pytest-agent-bdd',
          ariaLabel: 'GitHub',
        },
      ],
    },
  }),
)
