// Minimal Exif parser — dumps IFD entries from the eXIf chunk of a PNG.
const fs = require('fs');
const file = process.argv[2];
const buf = fs.readFileSync(file);

// find eXIf chunk
let off = 8; let exif = null;
while (off + 8 <= buf.length) {
  const len = buf.readUInt32BE(off);
  const type = buf.slice(off + 4, off + 8).toString('ascii');
  if (type === 'eXIf') { exif = buf.slice(off + 8, off + 8 + len); break; }
  off += 8 + len + 4;
}
if (!exif) { console.log('no eXIf chunk'); process.exit(0); }

const bigEndian = exif.slice(0, 2).toString('ascii') === 'MM';
console.log(`eXIf size: ${exif.length}, endian: ${bigEndian ? 'big' : 'little'}`);

function r16(o) { return bigEndian ? exif.readUInt16BE(o) : exif.readUInt16LE(o); }
function r32(o) { return bigEndian ? exif.readUInt32BE(o) : exif.readUInt32LE(o); }

const magic = r16(2); if (magic !== 42) console.log('warn: magic != 42');
const ifd0Off = r32(4);

const TYPE_SIZE = {1:1,2:1,3:2,4:4,5:8,6:1,7:1,8:2,9:4,10:8,11:4,12:8};
const TYPE_NAME = {1:'BYTE',2:'ASCII',3:'SHORT',4:'LONG',5:'RATIONAL',6:'SBYTE',7:'UNDEFINED',8:'SSHORT',9:'SLONG',10:'SRATIONAL',11:'FLOAT',12:'DOUBLE'};
const TAGS_IFD0 = {
  0x0100:'ImageWidth', 0x0101:'ImageLength', 0x010F:'Make', 0x0110:'Model',
  0x0112:'Orientation', 0x011A:'XResolution', 0x011B:'YResolution',
  0x0128:'ResolutionUnit', 0x0131:'Software', 0x0132:'DateTime',
  0x013B:'Artist', 0x8298:'Copyright', 0x8769:'ExifIFDPointer',
  0x8825:'GPSInfoPointer'
};
const TAGS_GPS = {
  0x0000:'GPSVersionID', 0x0001:'GPSLatitudeRef', 0x0002:'GPSLatitude',
  0x0003:'GPSLongitudeRef', 0x0004:'GPSLongitude', 0x0005:'GPSAltitudeRef',
  0x0006:'GPSAltitude', 0x0007:'GPSTimeStamp', 0x0008:'GPSSatellites',
  0x0009:'GPSStatus', 0x000A:'GPSMeasureMode', 0x000B:'GPSDOP',
  0x000C:'GPSSpeedRef', 0x000D:'GPSSpeed', 0x000E:'GPSTrackRef',
  0x000F:'GPSTrack', 0x0010:'GPSImgDirectionRef', 0x0011:'GPSImgDirection',
  0x0012:'GPSMapDatum', 0x0013:'GPSDestLatitudeRef', 0x0014:'GPSDestLatitude',
  0x0015:'GPSDestLongitudeRef', 0x0016:'GPSDestLongitude', 0x001D:'GPSDateStamp'
};

function readVal(off, type, count) {
  const sz = TYPE_SIZE[type];
  if (!sz) return `<unknown type ${type}>`;
  const total = sz * count;
  const loc = total > 4 ? r32(off) : off;
  const out = [];
  for (let i = 0; i < count; i++) {
    const p = loc + i * sz;
    if (type === 1 || type === 6 || type === 7) out.push(exif[p]);
    else if (type === 2) { /* ASCII handled below */ }
    else if (type === 3) out.push(r16(p));
    else if (type === 8) out.push(r16(p));
    else if (type === 4) out.push(r32(p));
    else if (type === 9) out.push(r32(p));
    else if (type === 5) out.push([r32(p), r32(p + 4)]);
    else if (type === 10) out.push([r32(p), r32(p + 4)]);
    else out.push('?');
  }
  if (type === 2) {
    const bytes = exif.slice(loc, loc + count);
    return bytes.toString('latin1').replace(/\0$/, '');
  }
  if (type === 5 || type === 10) {
    return out.map(([n, d]) => d === 0 ? `${n}/0` : `${n}/${d}(=${(n/d).toFixed(6)})`).join(', ');
  }
  return out.join(', ');
}

function readIFD(label, ifdOff, tagDict) {
  const count = r16(ifdOff);
  console.log(`-- ${label} @ ${ifdOff} (${count} entries)`);
  for (let i = 0; i < count; i++) {
    const eOff = ifdOff + 2 + i * 12;
    const tag = r16(eOff);
    const type = r16(eOff + 2);
    const cnt = r32(eOff + 4);
    const valOff = eOff + 8;
    const name = tagDict[tag] || `0x${tag.toString(16).padStart(4,'0')}`;
    const val = readVal(valOff, type, cnt);
    console.log(`   ${name} (tag=${tag} type=${TYPE_NAME[type]||type} count=${cnt}) = ${val}`);
    if (name === 'GPSInfoPointer') readIFD('GPS IFD', r32(valOff), TAGS_GPS);
    if (name === 'ExifIFDPointer') readIFD('Exif IFD', r32(valOff), {});
  }
}

readIFD('IFD0', ifd0Off, TAGS_IFD0);
