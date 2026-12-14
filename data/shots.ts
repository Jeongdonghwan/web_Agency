import { SITE_KEY } from '../lib/site';
// 실제 페이지 화면(public/shots/d-blog·d-product.jpg) — scripts/capture.py + rebrand_server.py 로 ONDA 표기로 다시 찍은 것.
export const shotSrc = (file: string) => `/${SITE_KEY === 'jd8' ? 'shots' : 'shots-' + SITE_KEY}/${file}.jpg`;
