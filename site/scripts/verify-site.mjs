import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import MiniSearch from 'minisearch';
import { miniSearch } from '../.vitepress/search-tokenizer.mjs';
import { ruleRoutes } from '../.vitepress/generated-sidebar.mjs';
import { base, builtFiles, dist as distDir, inspectPages, keywords } from './pages.mjs';

// Broken relative links, anchors, base escapes and duplicated IDs must be detected.
const mutation = inspectPages(new Map([
  ['a/index.html', `<a href="../b#%E4%B8%AD"></a><a href="../missing"></a><a href="${base}b#bad"></a>`],
  ['b.html', '<p id="中"></p><p id="中"></p><a href="./a/"></a>'],
]));
assert.deepEqual(mutation.errors.sort(), [
  'a/index.html: broken href ../missing', `a/index.html: broken href ${base}b#bad`, 'b.html: duplicate id #中',
].sort());
if (base !== '/') {
  const escaped = inspectPages(new Map([['index.html', '<a href="/index.html">outside base</a>']]));
  assert.deepEqual(escaped.errors, ['index.html: broken href /index.html']);
}
const files = new Map([...builtFiles()].map(name => [name,
  name.endsWith('.html') ? fs.readFileSync(path.join(distDir, name), 'utf8') : null]));
const { pages, errors, links } = inspectPages(files);
const routes = Object.entries(ruleRoutes);
assert.ok(routes.length);
for (const name of ['index', 'getting-started', 'configs', 'ide', 'ai', 'skill', 'changelog',
                    'guide/overview', 'guide/appendix', 'en/index', 'en/getting-started', 'en/rule-reference']) {
  if (!pages.has(name + '.html')) errors.push(`Missing page ${name}`);
}
for (const file of fs.readdirSync(new URL('../guide/', import.meta.url))) {
  if (file.endsWith('.md') && !pages.has('guide/' + file.slice(0, -3) + '.html')) errors.push(`Missing ${file}`);
}
for (const [id, route] of routes) {
  for (const name of [route.slice(1) + '.html', 'en/rule-reference.html']) {
    if (!pages.get(name)?.ids.has(id)) errors.push(`${name}: missing #${id}`);
  }
}

async function loadBuiltMiniSearch(prefix) {
  const chunksDir = path.join(distDir, 'assets', 'chunks');
  if (!fs.existsSync(chunksDir)) {
    errors.push(`Missing VitePress chunks directory: ${chunksDir}`);
    return null;
  }
  const files = fs.readdirSync(chunksDir).filter((f) => f.startsWith(prefix) && f.endsWith('.js'));
  if (files.length !== 1) {
    errors.push(`Expected exactly 1 local search index chunk starting with '${prefix}', found ${files.length}`);
    return null;
  }
  const mod = await import(pathToFileURL(path.join(chunksDir, files[0])).href);
  const jsonStr = typeof mod.default === 'string' ? mod.default : JSON.stringify(mod.default);
  return MiniSearch.loadJSON(jsonStr, {
    fields: ['title', 'titles', 'text'],
    storeFields: ['title', 'titles'],
    ...miniSearch.options,
    searchOptions: miniSearch.searchOptions,
  });
}

let queries = 0;
for (const locale of ['root', 'en']) {
  const index = await loadBuiltMiniSearch('@localSearchIndex' + locale);
  if (!index) continue;
  for (const [id, route] of routes) {
    const target = (locale === 'en' ? '/en/rule-reference' : route) + '#' + id;
    const first = index.search(id.toUpperCase())[0]?.id;
    if (!first?.endsWith(target)) errors.push(`${locale} ${id}: expected ${target}, got ${first}`);
    queries++;
  }
  for (const [query, domains] of Object.entries(keywords)) {
    if (locale === 'en' && /[^a-z]/i.test(query)) continue;
    const hits = index.search(query).slice(0, 16);
    if (!hits.some(hit => new RegExp(`#rs-(${domains})-`).test(hit.id))) {
      errors.push(`${locale} ${query}: ${hits.map(hit => hit.id).join(', ')}`);
    }
    queries++;
  }
}
if (errors.length) throw new Error(`${errors.length} site errors` + '\n' + errors.join('\n'));
console.log(`[PASS] ${base} ${pages.size} HTML pages, ${links} internal hrefs, ` +
  `${routes.length} anchors per language, ${queries} built-index searches.`);
