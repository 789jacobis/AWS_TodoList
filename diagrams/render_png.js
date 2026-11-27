// Render the editable SVG diagrams to PNG previews with the bundled sharp package.
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const dir = __dirname;
const files = fs.readdirSync(dir).filter((name) => /^0[1-5]_.*\.svg$/.test(name));

Promise.all(files.map(async (name) => {
  const source = path.join(dir, name);
  const output = path.join(dir, name.replace(/\.svg$/, '.png'));
  await sharp(source, { density: 150 }).png().toFile(output);
  process.stdout.write(`${name} -> ${path.basename(output)}\n`);
})).catch((error) => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
