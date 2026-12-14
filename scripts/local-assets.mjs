// Copy only the flag and API explorer assets that CricIQ serves locally.
import { copyFileSync, mkdirSync } from 'node:fs';
for (const path of ['public/flags','public/api-docs']) mkdirSync(path, { recursive: true });
const flags = 'ae af au bd bh bm ca gb-eng gb-sct hk id ie in je ke lk my na nl np nz om pg pk rw sg ug us za zw'.split(' ');
for (const code of flags) {
  copyFileSync(`node_modules/flag-icons/flags/4x3/${code}.svg`, `public/flags/${code}.svg`);
}
for (const file of ['LICENSE', 'swagger-ui-bundle.js', 'swagger-ui.css']) {
  copyFileSync(`node_modules/swagger-ui-dist/${file}`, `public/api-docs/${file}`);
}
