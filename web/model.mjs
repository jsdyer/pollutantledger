export function fold(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('en-CA');
}

export function selectRows(rows, query, facet, facetIndex, extra = () => true) {
  const words = fold(query).trim().split(/\s+/u).filter(Boolean);
  return rows.filter(row => (!facet || String(row[facetIndex]) === facet) && extra(row) &&
    (!words.length || words.every(word => fold(row.filter(cell => typeof cell !== 'string' ||
      !/^https?:\/\//i.test(cell)).join(' ')).includes(word))));
}

export function sourceLink(value) {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : '';
  } catch { return ''; }
}
