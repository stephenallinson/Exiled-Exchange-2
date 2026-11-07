// Native Wayland mode.
//
// On Wayland an app cannot grab global hotkeys, inject keys into another
// window, read the clipboard while unfocused or place its own window. In this
// mode all of that moves to the compositor (see /wayland in the repo root):
// the compositor grabs the hotkey, copies the item, reads it with wl-paste and
// POSTs it here. This app only shows the result.

import { randomBytes } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import type { IncomingMessage, Server, ServerResponse } from "node:http";
import type { Logger } from "../RemoteLogger";

export const isWaylandMode =
  process.platform === "linux" &&
  (process.argv.includes("--wayland") || process.env.EE2_WAYLAND === "1");

export interface ExternalItemText {
  text: string;
  // cursor position relative to the overlay window (= the game's screen)
  x: number;
  y: number;
  target: string;
  focusOverlay: boolean;
}

const MAX_BODY = 64 * 1024;
const INFO_FILE = path.join(
  process.env.XDG_RUNTIME_DIR || os.tmpdir(),
  "ee2-wayland.json",
);

export class WaylandBridge {
  // Required in the X-EE2-Token header. A custom header also forces a CORS
  // preflight, so web pages in a browser cannot POST here.
  private readonly token = randomBytes(24).toString("hex");
  private itemTextHandler?: (e: ExternalItemText) => void;

  constructor(
    server: Server,
    private logger: Logger,
  ) {
    server.addListener("request", this.handleRequest);
  }

  onItemText(cb: (e: ExternalItemText) => void) {
    this.itemTextHandler = cb;
  }

  writeInfoFile(port: number) {
    try {
      fs.rmSync(INFO_FILE, { force: true });
      fs.writeFileSync(INFO_FILE, JSON.stringify({ port, token: this.token }), {
        mode: 0o600,
      });
      this.logger.write(`info [Wayland] Listening, info in ${INFO_FILE}`);
    } catch (err) {
      this.logger.write(`error [Wayland] Cannot write ${INFO_FILE}: ${err}`);
    }
  }

  removeInfoFile() {
    fs.rmSync(INFO_FILE, { force: true });
  }

  private handleRequest = (req: IncomingMessage, res: ServerResponse) => {
    if (!req.url?.startsWith("/wayland/")) return;

    if (req.url !== "/wayland/item-text" || req.method !== "POST") {
      res.writeHead(404).end();
      return;
    }
    if (req.headers["x-ee2-token"] !== this.token) {
      res.writeHead(403).end();
      return;
    }

    let body = "";
    let tooBig = false;
    req.setEncoding("utf-8");
    req.on("data", (chunk: string) => {
      body += chunk;
      if (body.length > MAX_BODY) {
        tooBig = true;
        req.destroy();
      }
    });
    req.on("end", () => {
      if (tooBig) return;
      const parsed = parseItemText(body);
      if (!parsed) {
        res.writeHead(400).end();
        return;
      }
      res.writeHead(204).end();
      this.itemTextHandler?.(parsed);
    });
  };
}

function parseItemText(body: string): ExternalItemText | undefined {
  let data: unknown;
  try {
    data = JSON.parse(body);
  } catch {
    return undefined;
  }
  if (typeof data !== "object" || data === null) return undefined;
  const d = data as Record<string, unknown>;
  if (typeof d.text !== "string" || !d.text) return undefined;
  return {
    text: d.text,
    x: Number.isFinite(d.x) ? (d.x as number) : 0,
    y: Number.isFinite(d.y) ? (d.y as number) : 0,
    target: typeof d.target === "string" ? d.target : "price-check",
    focusOverlay: d.focusOverlay === true,
  };
}
