import { connect } from 'node:net';
const [name, ...rest] = process.argv.slice(2), s = connect(new URL(`run/${name}.sock`, import.meta.url).pathname, () => s.write(`${rest.join(' ')}\n`)); s.pipe(process.stdout); s.on('error', e => { console.log(`No phone: ${e.code}`); process.exit(1); });
