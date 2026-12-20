// Exercise the actual inline script with Node's URL API and a minimal DOM.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('docs/index.html', 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const elements = new Map();
function element() {
  return {
    children: [],
    append(child) { this.children.push(child); },
    replaceChildren() { this.children = []; },
    focus() {}
  };
}
function select(name) {
  if (!elements.has(name)) elements.set(name, element());
  return elements.get(name);
}
const context = vm.createContext({
  URL, document: {querySelector: select, createElement: element}
});
vm.runInContext(script, context);
select('#sample').onclick();
assert.equal(select('#status').textContent, '');
assert.equal(select('#summary').textContent, '8 findings');
assert.match(select('#risk').textContent, /2177 of 3077 clicks at risk \(70\.8%\)/);
assert.equal(select('tbody').children[0].children[1].textContent, 'Missing');
assert.equal(context.path('https://example.org/a%20b/?x=2'), '/a b?x=2');
const data = context.parse('source,destination\n/a,/b\n/b,/a\n/c,/c\n/d,/b\n/cart,/\n/z,/x\n/z,/y');
const {rows} = context.compare(data, data, []);
assert.equal(rows.map(r=>r[1]).join(), 'Loop,Loop,Self,Chain,Homepage,Reserved,Conflict');
assert.ok(context.csv(rows).includes('"Critical","Loop","/a"'));
const long = Array.from({length:10000}, (_,i)=>['/'+i,'/'+(i+1)]);
assert.equal(context.compare(long,long,[]).rows.length,9999);
