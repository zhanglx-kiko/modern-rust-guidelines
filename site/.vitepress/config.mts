import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitepress';
import { zhGuideSidebar } from './generated-sidebar.mjs';
import { miniSearch } from './search-tokenizer.mjs';

const REPO_URL = 'https://github.com/zhanglx-kiko/modern-rust-guidelines';
const base = process.env.VITEPRESS_BASE || '/modern-rust-guidelines/';

export default defineConfig({
  title: '现代 Rust 开发手册（凌霄版）',
  description: 'Modern Rust Guidelines (Lingxiao Edition) — 现代 Rust 工程规范、可验证样板、可复用配置与 AI 协同指引',
  base,
  cleanUrls: true,
  // Only replace the pinned default theme's locale resolver. Keep native menus on all viewports.
  vite: {
    plugins: [{
      name: 'handbook-locale-links',
      enforce: 'pre',
      resolveId(source, importer) {
        if (source === '../composables/langs' && importer?.includes('/theme-default/components/VPNav')) {
          return fileURLToPath(new URL('./theme/languages.ts', import.meta.url));
        }
      },
    }],
  },
  lastUpdated: false,
  ignoreDeadLinks: false,
  head: [
    ['link', { rel: 'icon', href: 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"%3E%3Crect width="32" height="32" rx="6" fill="%23c2410c"/%3E%3Ctext x="6" y="25" font-size="26" fill="white"%3ER%3C/text%3E%3C/svg%3E' }],
    ['meta', { name: 'theme-color', content: '#c2410c' }],
  ],
  themeConfig: {
    siteTitle: '现代 Rust 开发手册（凌霄版）',
    socialLinks: [
      { icon: 'github', link: REPO_URL },
    ],
    search: {
      provider: 'local',
      options: {
        detailedView: true,
        disableQueryPersistence: true,
        miniSearch,
        locales: {
          root: {
            translations: {
              button: {
                buttonText: '搜索规则 / 关键词',
                buttonAriaLabel: '搜索文档',
              },
              modal: {
                displayDetails: '显示详细匹配片段',
                resetButtonTitle: '清空搜索',
                backButtonTitle: '关闭搜索',
                noResultsText: '未找到匹配规则，可尝试规则 ID（如 RS-ERR-001）或关键词',
                footer: {
                  selectText: '跳转',
                  navigateText: '切换',
                  closeText: '关闭',
                },
              },
            },
          },
          en: {
            translations: {
              button: {
                buttonText: 'Search rules',
                buttonAriaLabel: 'Search documentation',
              },
            },
          },
        },
      },
    },
    footer: {
      message: '遵循 Apache License 2.0 开源许可 · v0.1.0-dev（开发版初稿）',
      copyright: 'Modern Rust Guidelines (Lingxiao Edition)',
    },
  },
  locales: {
    root: {
      label: '简体中文',
      lang: 'zh-CN',
      themeConfig: {
        nav: [
          { text: '快速开始', link: '/getting-started' },
          { text: '全书手册', link: '/guide/overview' },
          { text: '附录映射', link: '/guide/appendix' },
          { text: '工程配置', link: '/configs' },
          { text: 'IDE 接入', link: '/ide' },
          { text: 'AI 与 Skill', items: [
            { text: '下游 AI 指引', link: '/ai' },
            { text: 'Agent Skill', link: '/skill' },
          ] },
          { text: '变更日志', link: '/changelog' },
        ],
        sidebar: {
          '/guide/': zhGuideSidebar,
          '/getting-started': zhGuideSidebar,
          '/configs': zhGuideSidebar,
          '/ide': zhGuideSidebar,
          '/ai': zhGuideSidebar,
          '/skill': zhGuideSidebar,
          '/changelog': zhGuideSidebar,
        },
        outline: {
          level: [2, 3],
          label: '本页目录',
        },
        docFooter: {
          prev: '上一章',
          next: '下一章',
        },
      },
    },
    en: {
      label: 'English',
      lang: 'en-US',
      title: 'Modern Rust Guidelines',
      description: 'Lingxiao Edition — Modern Rust engineering rules, verifiable samples, reusable configs, and AI collaboration kit.',
      themeConfig: {
        siteTitle: 'Modern Rust Guidelines',
        nav: [
          { text: 'Getting Started', link: '/en/getting-started' },
          { text: 'Rule Reference', link: '/en/rule-reference' },
          { text: 'Chinese Manual', link: '/guide/overview' },
        ],
        sidebar: {
          '/en/': [
            {
              text: 'English Quick Entry',
              items: [
                { text: 'Overview', link: '/en/' },
                { text: 'Getting Started', link: '/en/getting-started' },
                { text: 'Complete Rule Reference', link: '/en/rule-reference' },
              ],
            },
            {
              text: 'Project Companions (ZH)',
              items: [
                { text: 'Authoritative Chinese Manual', link: '/guide/overview' },
                { text: 'Reusable Configs', link: '/configs' },
                { text: 'IDE Integration (RustRover / VS Code)', link: '/ide' },
                { text: 'Downstream AI Guide', link: '/ai' },
                { text: 'Agent Skill', link: '/skill' },
              ],
            },
          ],
        },
        outline: {
          level: [2, 3],
          label: 'On this page',
        },
      },
    },
  },
});
