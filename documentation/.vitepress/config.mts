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
      'Behavioral acceptance testing for AI agents with Gherkin and pytest.',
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
      nav: [
        { text: 'PyPI', link: 'https://pypi.org/project/pytest-agent-bdd/' },
        {
          text: 'GitHub',
          link: 'https://github.com/bernard357/pytest-agent-bdd',
        },
      ],
      editLink: {
        pattern:
          'https://github.com/bernard357/pytest-agent-bdd/edit/main/documentation/:path',
        text: 'Edit this page on GitHub',
      },
      sidebar,
      search: {
        provider: 'local',
      },
      socialLinks: [
        {
          icon: 'github',
          link: 'https://github.com/bernard357/pytest-agent-bdd',
        },
      ],
    },
  }),
)
