// Static PNG analyser: header check, chunk walk, trailing-data detection, tEXt/iTXt/zTXt dump.
// No network, no execution. Only reads the file bytes.
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const file = process.argv[2];
if (!file) { console.error('usage: image_scan.js <file>'); process.exit(2); }
const buf = fs.readFileSync(file);
console.log(`file: ${file}`);
console.log(`size: ${buf.length} bytes`);

const PNG_SIG = Buffer.from([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]);
const JPEG_SOI = Buffer.from([0xFF, 0xD8]);

function hex(b) { return b.slice(0, 16).toString('hex'); }
console.log(`first 16 bytes: ${hex(buf)}`);
console.log(`last  16 bytes: ${buf.slice(-16).toString('hex')}`);

if (buf.slice(0, 8).equals(PNG_SIG)) {
  console.log('signature: PNG');
  let off = 8, idx = 0, iendSeenAt = -1;
  const chunks = [];
  while (off + 8 <= buf.length) {
    const len = buf.readUInt32BE(off);
    const type = buf.slice(off + 4, off + 8).toString('ascii');
    const dataStart = off + 8;
    const dataEnd = dataStart + len;
    const crcEnd = dataEnd + 4;
    if (crcEnd > buf.length) {
      console.log(`  [${idx}] MALFORMED chunk at ${off}: type=${type} len=${len} (exceeds file)`);
      break;
    }
    chunks.push({ off, type, len, dataStart, dataEnd });
    if (type === 'IEND') { iendSeenAt = crcEnd; }
    off = crcEnd;
    idx++;
  }
  console.log(`chunks: ${chunks.length}`);
  const typeCounts = {};
  for (const c of chunks) typeCounts[c.type] = (typeCounts[c.type] || 0) + 1;
  console.log('chunk histogram:', JSON.stringify(typeCounts));

  // Trailing data after IEND
  if (iendSeenAt > 0) {
    const tail = buf.length - iendSeenAt;
    console.log(`bytes after IEND (trailing data): ${tail}`);
    if (tail > 0) {
      console.log(`  trailing first 64 bytes (hex): ${buf.slice(iendSeenAt, iendSeenAt + 64).toString('hex')}`);
      console.log(`  trailing first 64 bytes (ascii-ish): ${buf.slice(iendSeenAt, iendSeenAt + 64).toString('latin1').replace(/[^\x20-\x7e]/g, '.')}`);
    }
  } else {
    console.log('IEND not found');
  }

  // Dump IHDR
  const ihdr = chunks.find(c => c.type === 'IHDR');
  if (ihdr) {
    const w = buf.readUInt32BE(ihdr.dataStart);
    const h = buf.readUInt32BE(ihdr.dataStart + 4);
    const bd = buf[ihdr.dataStart + 8];
    const ct = buf[ihdr.dataStart + 9];
    const cm = buf[ihdr.dataStart + 10];
    const fm = buf[ihdr.dataStart + 11];
    const im = buf[ihdr.dataStart + 12];
    console.log(`IHDR: ${w}x${h} bit_depth=${bd} color_type=${ct} compression=${cm} filter=${fm} interlace=${im}`);
  }

  // Dump tEXt/iTXt/zTXt
  for (const c of chunks) {
    if (c.type === 'tEXt' || c.type === 'iTXt' || c.type === 'zTXt') {
      const data = buf.slice(c.dataStart, c.dataEnd);
      console.log(`  ${c.type} chunk @${c.off} len=${c.len}:`);
      console.log(`    raw hex (first 128): ${data.slice(0, 128).toString('hex')}`);
      // tEXt: keyword\0text
      if (c.type === 'tEXt') {
        const nul = data.indexOf(0);
        const kw = data.slice(0, nul).toString('latin1');
        const txt = data.slice(nul + 1).toString('latin1');
        console.log(`    keyword: ${JSON.stringify(kw)}`);
        console.log(`    text:    ${JSON.stringify(txt.slice(0, 500))}`);
      }
      if (c.type === 'zTXt') {
        const nul = data.indexOf(0);
        const kw = data.slice(0, nul).toString('latin1');
        const comp = data[nul + 1];
        try {
          const txt = zlib.inflateSync(data.slice(nul + 2)).toString('latin1');
          console.log(`    keyword: ${JSON.stringify(kw)} (comp=${comp})`);
          console.log(`    text:    ${JSON.stringify(txt.slice(0, 500))}`);
        } catch (e) {
          console.log(`    zlib error: ${e.message}`);
        }
      }
      if (c.type === 'iTXt') {
        console.log(`    (iTXt — raw ascii extract): ${data.toString('latin1').slice(0, 500).replace(/[^\x20-\x7e\t\n]/g, '.')}`);
      }
    }
    // Other rare/private chunks worth flagging
    if (!['IHDR','IDAT','IEND','PLTE','tRNS','gAMA','cHRM','sRGB','iCCP','tIME','pHYs','bKGD','hIST','sPLT','sBIT','tEXt','iTXt','zTXt','eXIf'].includes(c.type)) {
      console.log(`  [!] non-standard chunk type: ${c.type} len=${c.len}`);
    }
    if (c.type === 'eXIf') {
      console.log(`  eXIf chunk @${c.off} len=${c.len}: first 64 hex = ${buf.slice(c.dataStart, c.dataStart + 64).toString('hex')}`);
    }
  }
} else if (buf.slice(0, 2).equals(JPEG_SOI)) {
  console.log('signature: JPEG');
  // Find EOI (0xFFD9)
  let eoi = -1;
  for (let i = buf.length - 2; i >= 0; i--) {
    if (buf[i] === 0xFF && buf[i + 1] === 0xD9) { eoi = i + 2; break; }
  }
  console.log(`JPEG EOI at: ${eoi} (file size ${buf.length})`);
  if (eoi > 0) {
    const tail = buf.length - eoi;
    console.log(`trailing bytes after EOI: ${tail}`);
    if (tail > 0) console.log(`  first 64 hex: ${buf.slice(eoi, eoi + 64).toString('hex')}`);
  }
} else {
  console.log('signature: UNKNOWN (not PNG, not JPEG)');
}
