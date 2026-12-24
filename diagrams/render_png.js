// Render the editable SVG diagrams to PNG previews with the bundled sharp package.
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const dir = __dirname;
const available = fs.readdirSync(dir).filter(
  (name) => /^0[1-5]_.*\.svg$/.test(name) || name === 'classic_ec2.svg'
);
const requested = process.argv.slice(2);
const files = requested.length ? requested : available;
if (files.some((name) => !available.includes(name))) {
  throw new Error('Pass an SVG filename from the project diagrams directory');
}

Promise.all(files.map(async (name) => {
  const source = path.join(dir, name);
  const output = path.join(dir, name.replace(/\.svg$/, '.png'));
  await sharp(source, { density: 150 }).png().toFile(output);
  process.stdout.write(`${name} -> ${path.basename(output)}\n`);
})).catch((error) => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
