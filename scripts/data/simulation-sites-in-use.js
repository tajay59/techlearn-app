// The sites that simulation blocks use, in every saved version: run before
// deploying the list of simulation sites (Security model SD-7), and add any
// site that isn't on the list under Settings, Simulation sites. Read-only.
//
//   docker compose exec -T mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" \
//     -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin techlearn' \
//     < scripts/data/simulation-sites-in-use.js

const hosts = new Set()
const walk = blocks => (blocks || []).forEach(b => {
  const p = b.props || {}
  const src = p.src || p.embed_src
  if (/^sim_/.test(b.type || '') && src) {
    try { hosts.add(new URL(String(src).trim()).hostname.toLowerCase()) } catch (e) { /* not an address */ }
  }
  walk(b.children)
})
db.versions.find({}, { 'page_tree.layout': 1 }).forEach(v => walk(v.page_tree && v.page_tree.layout))
print([...hosts].sort())
