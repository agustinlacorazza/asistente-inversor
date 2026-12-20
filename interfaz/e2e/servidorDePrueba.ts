import { spawn, spawnSync, type ChildProcessWithoutNullStreams } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

// Arranque del servidor de prueba aislado (carpeta temporal, clientes de IA simulados) para las pruebas de G27.
const DIR_E2E = path.dirname(fileURLToPath(import.meta.url));

function matarArbol(proc: ChildProcessWithoutNullStreams): void {
  // uv envuelve a python en un proceso hijo: proc.kill() en Windows no lo alcanza y lo deja huérfano.
  if (proc.killed || proc.exitCode !== null || !proc.pid) return;
  if (process.platform === "win32") {
    spawnSync("taskkill", ["/pid", String(proc.pid), "/t", "/f"]);
  } else {
    proc.kill();
  }
}

export interface InfoServidor {
  puerto: number;
  urlBase: string;
  urlArranque: string;
}

export async function iniciarServidor(modo: "vacio" | "sembrado"): Promise<{
  info: InfoServidor;
  cerrar: () => void;
}> {
  const rutaScript = path.resolve(DIR_E2E, "servidor_prueba.py");
  const args = ["run", "python", rutaScript];
  if (modo === "sembrado") args.push("--sembrado");

  const proc: ChildProcessWithoutNullStreams = spawn("uv", args, {
    cwd: path.resolve(DIR_E2E, "../.."),
    stdio: ["pipe", "pipe", "pipe"],
  });

  const info = await new Promise<InfoServidor>((resolve, reject) => {
    let errBuf = "";
    const timer = setTimeout(() => {
      reject(new Error(`Timeout servidor (${modo}): ${errBuf}`));
    }, 45_000);

    const esperarListo = async (parsed: InfoServidor) => {
      const limite = Date.now() + 15_000;
      while (Date.now() < limite) {
        try {
          const r = await fetch(`${parsed.urlBase}/api/v1/salud`);
          if (r.ok) {
            clearTimeout(timer);
            resolve(parsed);
            return;
          }
        } catch {
          // Puerto todavía abriéndose
        }
        await new Promise((res) => setTimeout(res, 100));
      }
      clearTimeout(timer);
      reject(new Error("El servidor no respondió /api/v1/salud a tiempo"));
    };

    proc.stdout.on("data", (chunk: Buffer) => {
      for (const linea of chunk.toString("utf-8").split(/\r?\n/)) {
        if (!linea.trim()) continue;
        try {
          const parsed = JSON.parse(linea) as InfoServidor;
          if (parsed.urlBase && parsed.urlArranque) {
            void esperarListo(parsed);
            return;
          }
        } catch {
          // Línea no JSON
        }
      }
    });

    proc.stderr.on("data", (chunk: Buffer) => {
      errBuf += chunk.toString("utf-8");
    });

    proc.on("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Servidor salió con código ${String(code)}: ${errBuf}`));
    });
  });

  return {
    info,
    cerrar: () => {
      matarArbol(proc);
    },
  };
}
