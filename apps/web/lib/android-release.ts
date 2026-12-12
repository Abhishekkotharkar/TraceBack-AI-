import { readFile, stat } from "node:fs/promises";
import path from "node:path";

export async function androidRelease() {
  const directory = process.env.TRACEBACK_ANDROID_DOWNLOAD_DIR;
  if (!directory || !path.isAbsolute(directory)) return null;
  try {
    const manifest = JSON.parse(await readFile(path.join(directory, "current.json"), "utf8"));
    const { version, sha256, size } = manifest;
    if (typeof version !== "string" || !/^\d+\.\d+\.\d+$/.test(version) ||
        typeof sha256 !== "string" || !/^[a-f0-9]{64}$/.test(sha256) ||
        !Number.isSafeInteger(size) || size < 1) return null;
    const file = path.join(directory, sha256 + ".apk");
    const info = await stat(file);
    return info.isFile() && info.size === size ? { version, sha256, size, file } : null;
  } catch { return null; }
}
