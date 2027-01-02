// The names that a script uses and never defines, and the imports that it never uses: `node --expose-internals tools/ci/names.cjs FILE...` writes them as JSON.
// A name that was left behind when code moved to another file fails only when its line runs. The parser is the one inside Node, so nothing is installed.
const acorn = require('internal/deps/acorn/acorn/dist/acorn'), walk = require('internal/deps/acorn/acorn-walk/dist/walk'), { readFileSync } = require('fs');
const names = p => !p ? [] : p.type === 'Identifier' ? [p.name] : p.type === 'ObjectPattern' ? p.properties.flatMap(q => names(q.value ?? q.argument)) : p.type === 'ArrayPattern' ? p.elements.flatMap(names)
  : p.type === 'AssignmentPattern' ? names(p.left) : p.type === 'RestElement' ? names(p.argument) : [];
const out = {};
for (const file of process.argv.slice(2)) {
  const ast = acorn.parse(readFileSync(file, 'utf8'), { ecmaVersion: 'latest', sourceType: 'module' }), has = new Set(), uses = new Set(), imports = [];
  walk.full(ast, n => {
    if (n.type === 'VariableDeclarator') names(n.id).forEach(x => has.add(x));
    else if (n.type === 'CatchClause') names(n.param).forEach(x => has.add(x));
    else if (n.type === 'ImportDeclaration') for (const s of n.specifiers) { has.add(s.local.name); imports.push(s.local.name); }
    else if (n.type === 'Identifier') uses.add(n.name);
    if (/Function|Class/.test(n.type)) { if (n.id) has.add(n.id.name); n.params?.flatMap(names).forEach(x => has.add(x)); }
    if (n.type === 'ExportNamedDeclaration') for (const s of n.specifiers) uses.add(s.local.name);
  });
  out[file] = { has: [...has], unknown: [...uses].filter(x => !has.has(x)), unused: imports.filter(x => !uses.has(x)) };
}
console.log(JSON.stringify(out));
