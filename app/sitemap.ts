import fs from 'fs';
import type { MetadataRoute } from 'next';
import { SITE_URL } from '../lib/site';

// ONDA 는 메인 한 장만 둔다. lastmod 는 메인 파일의 실제 수정 시각.
export default function sitemap(): MetadataRoute.Sitemap {
  return [{ url: `${SITE_URL}/`, lastModified: fs.statSync('app/page.tsx').mtime, changeFrequency: 'weekly', priority: 1 }];
}
