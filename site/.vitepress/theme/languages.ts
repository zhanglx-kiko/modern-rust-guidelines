import { computed } from 'vue';
import { useData } from 'vitepress';
import { ruleRoutes } from '../generated-sidebar.mjs';

// VitePress adds the configured base to these root-relative menu links.
export function useLangs() {
  const { localeIndex, page, hash, site } = useData();
  const currentLang = computed(() => ({
    label: site.value.locales[localeIndex.value].label,
    link: localeIndex.value === 'en' ? '/en/' : '/',
  }));
  const localeLinks = computed(() => {
    const en = localeIndex.value === 'en';
    const text = site.value.locales[en ? 'root' : 'en'].label;
    const id = hash.value.slice(1).toLowerCase();
    const path = page.value.relativePath;
    const routes: Record<string, string> = ruleRoutes;
    let link = en ? '/' : '/en/';
    if (path.endsWith('getting-started.md')) link = `${link}getting-started`;
    if (path.startsWith('guide/')) link = '/en/rule-reference';
    if (path === 'en/rule-reference.md') link = '/guide/overview';
    if (Object.hasOwn(routes, id)) link = `${en ? routes[id] : '/en/rule-reference'}#${id}`;
    return [{ text, link }];
  });
  return { currentLang, localeLinks };
}
