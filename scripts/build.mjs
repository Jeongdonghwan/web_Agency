// 상호별 빌드. 결과는 dist/<상호>/ 에 생긴다 (ONDA = 키 jd8 → dist/onda/, 메인 한 장).
//
//   node scripts/build.mjs jd8                      ONDA 홈페이지 웹문서 (onda.jd8.co.kr)
//   node scripts/build.mjs fortune                  포춘마케팅 (메인 한 장, 검색 제외)
//   node scripts/build.mjs hco                      에이치코 (메인 한 장, 검색 제외, 상담 문의란)
import { spawnSync } from 'child_process';
import fs from 'fs';
import path from 'path';

const args = process.argv.slice(2);
const site = ['fortune', 'hco'].includes(args[0]) ? args[0] : 'jd8';
const env = { ...process.env, NEXT_PUBLIC_SITE: site, NODE_OPTIONS: process.env.NODE_OPTIONS || '--max-old-space-size=6144' };

const run = (cmd, a) => spawnSync(cmd, a, { stdio: 'inherit', shell: true, env });
const rm = (p) => fs.rmSync(p, { recursive: true, force: true });
const root = process.cwd();
const out = path.join(root, 'out');

if (run('npx', ['next', 'build']).status !== 0) process.exit(1);

if (site === 'jd8') {
  // 포춘마케팅 전용 썸네일은 본 사이트에 두지 않는다
  for (const s of ['fortune', 'hco']) { rm(path.join(out, 'og', `main-${s}.jpg`)); rm(path.join(out, `shots-${s}`)); }
} else {
  // 한 장짜리: 하위 페이지·사이트맵·RSS·다른 썸네일을 지운다
  for (const d of ['제작', '업종', '가이드', 'about', 'rss.xml', 'sitemap.xml', 'llms.txt']) rm(path.join(out, d));
  for (const f of fs.readdirSync(path.join(out, 'og'))) if (f !== `main-${site}.jpg`) rm(path.join(out, 'og', f));
  for (const f of fs.readdirSync(out)) if (/^[0-9a-f]{32}\.txt$/.test(f)) rm(path.join(out, f)); // IndexNow 키 파일
  rm(path.join(out, 'shots')); // 본 사이트용 화면(JD8 표기)은 두지 않는다
  for (const s of ['fortune', 'hco']) if (s !== site) rm(path.join(out, `shots-${s}`)); // 다른 상호 화면도
}

const dist = path.join(root, 'dist', site === 'jd8' ? 'onda' : site);
rm(dist);
fs.mkdirSync(path.dirname(dist), { recursive: true });
fs.renameSync(out, dist);
const count = (d) => fs.readdirSync(d, { withFileTypes: true }).reduce((a, e) => a + (e.isDirectory() ? count(path.join(d, e.name)) : e.name === 'index.html' ? 1 : 0), 0);
console.log(`완료: ${path.relative(root, dist)} — 페이지 ${count(dist)}쪽`);
