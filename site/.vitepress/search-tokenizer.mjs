// Custom bilingual (ZH + EN + Rust) tokenizer for VitePress MiniSearch local search.
// Recognizes permanent rule IDs (`RS-ERR-001`), Rust tokens (`unwrap`, `Mutex`, `clone`,
// `non_exhaustive`), CJK unigrams/bigrams (`生命周期`, `取消安全`, `错误处理`), and domain synonyms.

// VitePress serializes each callback separately. No imports or module-local captures here.
export function tokenizeDocument(text) {
  const RULE_ID_RE = /\brs-[a-z]{2,6}-\d{3}\b/g;
  const ASCII_TOKEN_RE = /[a-z0-9_]+(?:-[a-z0-9_]+)*/g;
  const CJK_SEQ_RE = /[\u3400-\u9fff]+/g;

  const SYNONYMS = new Map([
    ['生命周期', ['lifetime', 'lifetimes']],
    ['取消安全', ['cancellation', 'cancel', 'select']],
    ['错误处理', ['result', 'error', 'unwrap', 'expect']],
    ['借用', ['borrow', 'borrowing']],
    ['所有权', ['ownership', 'move']],
    ['溢出', ['overflow', 'checked', 'saturating', 'wrapping']],
    ['克隆', ['clone', 'copy']],
    ['互斥锁', ['mutex', 'poison', 'lock']],
    ['异步', ['async', 'future', 'tokio']],
    ['序列化', ['serde', 'json', 'patchfield']],
    ['不安全', ['unsafe', 'soundness', 'ffi']],
  ]);

  function addCjkNgrams(seq, out) {
    if (seq.length <= 4) {
      out.add(seq);
    }
    for (let i = 0; i < seq.length; i += 1) {
      out.add(seq[i]);
      if (i + 1 < seq.length) {
        out.add(seq.slice(i, i + 2));
      }
      if (i + 2 < seq.length) {
        out.add(seq.slice(i, i + 3));
      }
    }
  }

  function addAsciiTokens(raw, out) {
    for (const match of raw.matchAll(ASCII_TOKEN_RE)) {
      const tok = match[0];
      if (!tok) continue;
      out.add(tok);
      if (tok.includes('_') || tok.includes('-')) {
        for (const part of tok.split(/[_-]+/)) {
          if (part.length >= 2) out.add(part);
        }
      }
    }
  }

  if (!text) return [];
  const lower = String(text).toLowerCase();
  const tokens = new Set();

  for (const m of lower.matchAll(RULE_ID_RE)) {
    const rid = m[0];
    tokens.add(rid);
    tokens.add(rid.replace(/-/g, ''));
  }

  addAsciiTokens(lower, tokens);

  for (const m of lower.matchAll(CJK_SEQ_RE)) {
    const seq = m[0];
    addCjkNgrams(seq, tokens);
    for (const [zhKey, enList] of SYNONYMS.entries()) {
      if (seq.includes(zhKey)) {
        tokens.add(zhKey);
        for (const syn of enList) tokens.add(syn);
      }
    }
  }

  return Array.from(tokens);
}

export function tokenizeQuery(query) {
  if (!query) return [];
  const trimmed = String(query).trim().toLowerCase();
  if (!trimmed) return [];

  // A partially entered ID must also stay atomic. MiniSearch performs prefix matching.
  if (/^rs(?:-[a-z]*(?:-\d*)?)?$/.test(trimmed)) return [trimmed];
  const tokens = new Set(trimmed.match(/[a-z0-9_]+(?:-[a-z0-9_]+)*/g) || []);
  for (const seq of trimmed.match(/[\u3400-\u9fff]+/g) || []) {
    if (seq.length < 3) tokens.add(seq);
    else for (let i = 0; i + 1 < seq.length; i++) tokens.add(seq.slice(i, i + 2));
  }
  return Array.from(tokens);
}

export const miniSearch = {
  options: { tokenize: tokenizeDocument },
  searchOptions: {
    tokenize: tokenizeQuery,
    combineWith: 'AND',
    fuzzy: 0.12,
    prefix: true,
    boost: { title: 4, titles: 2.5, text: 1 },
    boostDocument: (id, term) => String(id).endsWith('#' + term) ? 100 : 1,
  },
};
