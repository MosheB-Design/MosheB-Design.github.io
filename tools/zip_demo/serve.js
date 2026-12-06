// serves tools/ to the page at http://local.test/ (so the scene can load ../third_party/xr-hand-right.glb)
const fs = require('fs'), path = require('path');
module.exports = async page => page.route('http://local.test/**', r => {
  const f = path.join(__dirname, '..', decodeURIComponent(new URL(r.request().url()).pathname));
  r.fulfill({ body: fs.readFileSync(f), contentType: f.endsWith('.html') ? 'text/html' : f.endsWith('.json') ? 'application/json' : 'model/gltf-binary' }); });
