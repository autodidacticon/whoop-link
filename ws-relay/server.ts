const PORT = Number(process.env.WS_RELAY_PORT) || 8090;

type Client = {
  ws: ServerWebSocket<ClientData>;
  id: string;
  name: string;
  channel: string;
  timestamps: number[];
};

type ClientData = {
  id: string;
  name: string;
  channel: string;
};

type IncomingMessage = {
  type: "request" | "response" | "list";
  replyTo?: number;
  target?: string;
  payload?: unknown;
};

const clients = new Map<string, Client>();
let seq = 0;

const RATE_LIMIT = 10;
const RATE_WINDOW_MS = 1000;

function isRateLimited(client: Client): boolean {
  const now = Date.now();
  client.timestamps = client.timestamps.filter((t) => now - t < RATE_WINDOW_MS);
  if (client.timestamps.length >= RATE_LIMIT) return true;
  client.timestamps.push(now);
  return false;
}

function relay(
  channel: string,
  message: object,
  excludeId?: string,
  targetId?: string,
) {
  const json = JSON.stringify(message);
  if (targetId) {
    const target = clients.get(targetId);
    if (target && target.channel === channel) {
      target.ws.send(json);
    }
    return;
  }
  for (const client of clients.values()) {
    if (client.channel === channel && client.id !== excludeId) {
      client.ws.send(json);
    }
  }
}

const server = Bun.serve<ClientData>({
  port: PORT,
  fetch(req, server) {
    const url = new URL(req.url);

    if (url.pathname === "/health") {
      const byChannel: Record<string, string[]> = {};
      for (const c of clients.values()) {
        (byChannel[c.channel] ??= []).push(c.name);
      }
      return new Response(
        JSON.stringify({ status: "ok", clients: clients.size, channels: byChannel }),
        { headers: { "Content-Type": "application/json" } },
      );
    }

    const channel = url.searchParams.get("channel") || "default";
    const name = url.searchParams.get("name") || "anonymous";
    const id = crypto.randomUUID();

    const upgraded = server.upgrade(req, { data: { id, name, channel } });
    if (!upgraded) {
      return new Response("WebSocket upgrade failed", { status: 400 });
    }
  },

  websocket: {
    open(ws) {
      const { id, name, channel } = ws.data;
      clients.set(id, { ws, id, name, channel, timestamps: [] });
      console.log(`[${channel}] +${name} (${id.slice(0, 8)}) — ${clients.size} connected`);

      ws.send(
        JSON.stringify({ type: "connected", id, name, channel }),
      );

      // Notify others in the channel
      relay(
        channel,
        { type: "peer-joined", id, name },
        id,
      );
    },

    message(ws, raw) {
      const { id, name, channel } = ws.data;
      const client = clients.get(id);
      if (!client) return;

      if (isRateLimited(client)) {
        ws.send(
          JSON.stringify({
            type: "error",
            message: `Rate limited (max ${RATE_LIMIT} msgs/${RATE_WINDOW_MS}ms)`,
          }),
        );
        return;
      }

      let msg: IncomingMessage;
      try {
        msg = JSON.parse(
          typeof raw === "string" ? raw : new TextDecoder().decode(raw),
        );
      } catch {
        ws.send(JSON.stringify({ type: "error", message: "Invalid JSON" }));
        return;
      }

      switch (msg.type) {
        case "request": {
          const msgSeq = ++seq;
          relay(
            channel,
            {
              type: "request",
              seq: msgSeq,
              from: id,
              fromName: name,
              payload: msg.payload,
            },
            id,
            msg.target,
          );
          ws.send(JSON.stringify({ type: "ack", seq: msgSeq }));
          break;
        }

        case "response": {
          if (msg.replyTo == null) {
            ws.send(
              JSON.stringify({
                type: "error",
                message: "response requires replyTo (seq number)",
              }),
            );
            return;
          }
          const msgSeq = ++seq;
          relay(
            channel,
            {
              type: "response",
              seq: msgSeq,
              replyTo: msg.replyTo,
              from: id,
              fromName: name,
              payload: msg.payload,
            },
            id,
            msg.target,
          );
          break;
        }

        case "list":
          ws.send(
            JSON.stringify({
              type: "clients",
              clients: [...clients.values()]
                .filter((c) => c.channel === channel)
                .map((c) => ({ id: c.id, name: c.name })),
            }),
          );
          break;

        default:
          ws.send(
            JSON.stringify({ type: "error", message: `Unknown type: ${msg.type}` }),
          );
      }
    },

    close(ws) {
      const { id, name, channel } = ws.data;
      clients.delete(id);
      console.log(`[${channel}] -${name} (${id.slice(0, 8)}) — ${clients.size} connected`);

      relay(channel, { type: "peer-left", id, name }, id);
    },
  },
});

console.log(`ws-relay listening on ws://localhost:${server.port}`);
