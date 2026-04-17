const fs = require('fs');
const path = require('path');
const { PNG } = require('pngjs');
const jsQR = require('jsqr');

const files = process.argv.slice(2);
if (files.length === 0) {
  console.error('Usage: node decode_qr.js <png> [<png>...]');
  process.exit(2);
}

for (const f of files) {
  try {
    const buf = fs.readFileSync(f);
    const png = PNG.sync.read(buf);
    const result = jsQR(new Uint8ClampedArray(png.data), png.width, png.height);
    if (result) {
      console.log(`FILE: ${f}`);
      console.log(`  size: ${png.width}x${png.height}`);
      console.log(`  data: ${result.data}`);
      console.log(`  version: ${result.version}`);
      console.log(`  location: TL=(${result.location.topLeftCorner.x},${result.location.topLeftCorner.y}) BR=(${result.location.bottomRightCorner.x},${result.location.bottomRightCorner.y})`);
    } else {
      console.log(`FILE: ${f} -- no QR decoded`);
    }
  } catch (e) {
    console.log(`FILE: ${f} -- error: ${e.message}`);
  }
}
