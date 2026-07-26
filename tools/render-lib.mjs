import { chromium } from 'playwright-core';
import path from 'node:path';
export const CHROME='/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
export async function launch(){
  return await chromium.launch({
    executablePath: CHROME,
    headless: true,
    args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader',
      '--ignore-gpu-blocklist','--enable-webgl','--no-sandbox','--disable-dev-shm-usage']
  });
}
export const fileUrl=(p)=>'file://'+path.resolve(p);
