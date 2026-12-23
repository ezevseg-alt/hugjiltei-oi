const http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const port = process.env.PORT || 3000;
const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.mp3': 'audio/mpeg', '.webmanifest': 'application/manifest+json' };
const hidden = ['server.js', 'package.json'];
const textTypes = ['.html', '.js', '.css', '.webmanifest', '.svg'];
http.createServer((req, res) => {
  const [rawPath, query] = req.url.split('?');
  let p = decodeURIComponent(rawPath);
  if (p === '/') p = '/index.html';
  const f = path.join(__dirname, path.normalize(p).replace(/^(\.\.[\/\\])+/, ''));
  if (!f.startsWith(__dirname) || hidden.includes(path.basename(f)) || f.includes(path.sep + 'tools' + path.sep)) { res.writeHead(404); return res.end('Not found'); }
  fs.stat(f, (e, st) => {
    if (e || !st.isFile()) { res.writeHead(404); return res.end('Not found'); }
    const ext = path.extname(f);
    const type = types[ext] || 'application/octet-stream';
    const headers = { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Last-Modified': st.mtime.toUTCString() };
    if (ext === '.mp3' && /(^|&)v=/.test(query || '')) headers['Cache-Control'] = 'public, max-age=31536000, immutable'; // хувилбартай sprite
    else if (['.mp3', '.png'].includes(ext)) headers['Cache-Control'] = 'public, max-age=86400';
    else headers['Cache-Control'] = 'no-cache'; // html, js: шинэчлэлт шууд хүрнэ (304-өөр хурдан шалгана)
    const ims = req.headers['if-modified-since'];
    if (ims && Math.floor(st.mtimeMs / 1000) <= Math.floor(Date.parse(ims) / 1000)) { res.writeHead(304, headers); return res.end(); }
    // текст файлыг шахаж илгээнэ
    if (textTypes.includes(ext) && /\bgzip\b/.test(req.headers['accept-encoding'] || '')) {
      delete headers['Accept-Ranges'];
      res.writeHead(200, Object.assign(headers, { 'Content-Encoding': 'gzip', 'Vary': 'Accept-Encoding' }));
      return fs.createReadStream(f).pipe(zlib.createGzip()).pipe(res);
    }
    // iPhone (Safari) дууг Range хүсэлтээр авдаг тул дэмжинэ
    const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
    if (m) {
      let start = m[1] === '' ? Math.max(0, st.size - parseInt(m[2], 10)) : parseInt(m[1], 10);
      let end = m[1] === '' || m[2] === '' ? st.size - 1 : Math.min(parseInt(m[2], 10), st.size - 1);
      if (start > end || start >= st.size) { res.writeHead(416, { 'Content-Range': 'bytes */' + st.size }); return res.end(); }
      res.writeHead(206, Object.assign(headers, { 'Content-Range': `bytes ${start}-${end}/${st.size}`, 'Content-Length': end - start + 1 }));
      return fs.createReadStream(f, { start, end }).pipe(res);
    }
    res.writeHead(200, Object.assign(headers, { 'Content-Length': st.size }));
    fs.createReadStream(f).pipe(res);
  });
}).listen(port, '0.0.0.0', () => console.log('Listening on ' + port));
