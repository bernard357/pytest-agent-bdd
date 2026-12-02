import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'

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
    srcExclude: ['conversation/**', 'contributors.md'],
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
      sidebar: [
        {
          text: 'Start here',
          items: [
            { text: 'Home', link: '/' },
            { text: 'Getting started', link: '/getting-started' },
            { text: 'Gherkin workbook', link: '/gherkin-workbook' },
          ],
        },
        {
          text: 'Guides',
          items: [
            { text: 'Writing a behavioral contract', link: '/contracting-guide' },
            { text: 'Writing an adapter', link: '/guides/adapters' },
            { text: 'Writing a judge', link: '/guides/judges' },
            { text: 'Validating a judge', link: '/guides/judge-validation' },
            { text: 'Recording and replaying runs', link: '/guides/record-replay' },
            { text: 'From a Spec Kit spec', link: '/guides/spec-kit' },
            { text: 'The puppet agent', link: '/puppet-workbook' },
          ],
        },
        {
          text: 'Use cases',
          items: [
            { text: 'Overview', link: '/use-cases/' },
            { text: 'Tool-using agent', link: '/use-cases/tool-using-agent' },
            { text: 'Non-deterministic agents', link: '/use-cases/non-deterministic-agents' },
            { text: 'Budget and safety', link: '/use-cases/budget-and-safety' },
            { text: 'Offline CI', link: '/use-cases/offline-ci' },
            { text: 'Trusting a judge', link: '/use-cases/trusting-a-judge' },
            { text: 'LangGraph agent', link: '/use-cases/langgraph-agent' },
            { text: 'Coding agent (Pi)', link: '/use-cases/coding-agent-pi' },
            { text: 'OpenAI Agents SDK', link: '/use-cases/openai-agents' },
            { text: 'Strands Agents', link: '/use-cases/strands' },
            { text: 'Pydantic AI', link: '/use-cases/pydantic-ai' },
          ],
        },
        {
          text: 'Reference',
          items: [{ text: 'Python API', link: '/reference' }],
        },
        {
          text: 'Design',
          items: [
            { text: 'Problem statement', link: '/problem-statement' },
            { text: 'Architecture', link: '/architecture' },
            { text: 'Literature', link: '/literature' },
          ],
        },
      ],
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
