import fs from '@ohos.file.fs';

export function isAliceHubGame(path: string): boolean {
  try {
    const names = fs.listFileSync(path).map((name: string) => name.toLowerCase());
    const system4 = names.some((name: string) => name.endsWith('.ain') && name !== 'system39.ain') ||
      names.includes('alicestart.ini') || names.includes('alicestart.chs') || names.includes('system40.ini');
    const system35 = names.some((name: string) => name.endsWith('sa.ald') || name.endsWith('sa_chs.ald')) ||
      names.includes('system39.ain') || names.includes('system39.ini') || names.includes('adisk.ald');
    const scenario = names.includes('adisk.dat') || names.includes('gdisk.dat') || names.includes('agame.dat');
    const graphics = names.some((name: string) => /^acg[0-9]?\.dat$/.test(name) || name === 'ag00.dat');
    return system4 || system35 || (scenario && graphics) ||
      (scenario && names.includes('system3.ini'));
  } catch (_) {
    return false;
  }
}
