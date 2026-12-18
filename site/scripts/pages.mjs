import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'parse5';

export const base = process.env.VITEPRESS_BASE || '/modern-rust-guidelines/';
export const dist = fileURLToPath(new URL('../.vitepress/dist/', import.meta.url));
export const keywords = {
  clone: 'own|perf|str', Mutex: 'con|async', unwrap: 'err', PatchField: 'ser',
  生命周期: 'own|async|ffi', 取消安全: 'async', 错误处理: 'err',
};

// Resolve browser paths against a finite list of built files, never the host filesystem.
export function resolveFile(files, pathname) {
  const url = decodeURIComponent(pathname);
  if (!url.startsWith(base)) return undefined;
  const name = url.slice(base.length);
  return [name, name + '.html', path.posix.join(name, 'index.html')].find(key => files.has(key));
}

function collect(node, page) {
  for (const { name, value } of node.attrs || []) {
    if (name === 'href') page.links.push(value);
    if (name === 'id') {
      if (page.ids.has(value)) page.errors.push(`duplicate id #${value}`);
      page.ids.add(value);
    }
  }
  for (const child of node.childNodes || []) collect(child, page);
}

export function inspectPages(files) {
  const pages = new Map();
  const errors = [];
  let links = 0;
  for (const [name, html] of files) {
    if (!name.endsWith('.html')) continue;
    const page = { ids: new Set(), links: [], errors: [] };
    collect(parse(html), page);
    pages.set(name, page);
  }
  for (const [name, page] of pages) {
    const source = 'https://site.invalid' + base + name.replace(/(?:^|(?<=\/))index\.html$|\.html$/, '');
    for (const href of page.links) {
      try {
        const url = new URL(href, source);
        if (url.origin !== 'https://site.invalid') continue;
        links++;
        const target = resolveFile(files, url.pathname);
        const id = decodeURIComponent(url.hash.slice(1));
        if (!target || (id && !pages.get(target)?.ids.has(id))) page.errors.push(`broken href ${href}`);
      } catch {
        page.errors.push(`invalid href ${href}`);
      }
    }
    errors.push(...page.errors.map(e => `${name}: ${e}`));
  }
  return { pages, links, errors };
}

export function builtFiles() {
  return new Set(fs.readdirSync(dist, { recursive: true }).filter(name =>
    fs.statSync(path.join(dist, name)).isFile()).map(name => name.replaceAll('\\', '/')));
}
