/* Inventario ripetibile anche da un git archive di una release precedente. */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { createHash } = require('node:crypto');
const root = path.resolve(process.argv[2] || path.join(__dirname, '..'));
const scope = { URL, self: { location: { href: 'https://example.test/flip/sw.js' }, addEventListener() {} } };
vm.runInNewContext(fs.readFileSync(path.join(root, 'sw.js'), 'utf8'), scope);
function walk(relative = '') {
  return fs.readdirSync(path.join(root, relative), { withFileTypes: true }).flatMap(entry => {
    if (['.git', '.lab', '__pycache__'].includes(entry.name)) return [];
    const child = path.join(relative, entry.name);
    if (entry.isDirectory()) return walk(child);
    return entry.isFile() ? [child] : [];
  });
}
const files = walk();
const assets = files.filter(file => file.startsWith('assets/'));
const graphics = /\.(svg|png|jpe?g|webp)$/i;
const seen = new Set();
let duplicates = 0;
let duplicateBytes = 0;
for (const file of assets.filter(file => graphics.test(file))) {
  const data = fs.readFileSync(path.join(root, file));
  const checksum = createHash('sha256').update(data).digest('hex');
  if (seen.has(checksum)) {
    duplicates++;
    duplicateBytes += data.length;
  }
  seen.add(checksum);
}
const offline = Array.isArray(scope.FILES) ? scope.FILES : Object.keys(scope.FILES);
const core = scope.CORE || offline;
console.log(JSON.stringify({ files: files.length, assets: assets.length, duplicates, duplicateBytes,
  offline: offline.length, precache: core.length,
  precacheBytes: core.reduce((size, file) => size + fs.statSync(path.join(root, file)).size, 0) }, null, 2));
