import { spawn } from "bun";

const RELAY_URL = process.env.WS_RELAY_URL || "ws://localhost:8090";
const CHANNEL = process.env.WS_RELAY_CHANNEL || "claude";
const NAME = process.env.WS_RELAY_NAME || "daemon";
const CLAUDE_CMD = process.env.CLAUDE_CMD || "claude";
const MAX_CONCURRENT = Number(process.env.MAX_CONCURRENT) || 2;
const RECONNECT_DELAY_MS = 3000;

let activeJobs = 0;

function connect() {
  const ws = new WebSocket(`${RELAY_URL}?channel=${CHANNEL}&name=${NAME}`);

  ws.onopen = () => {
    console.log(`[daemon] Connected to ${RELAY_URL} on channel "${CHANNEL}"`);
  };

  ws.onmessage = async (event) => {
    const msg = JSON.parse(event.data as string);

    if (msg.type === "connected") {
      console.log(`[daemon] Registered as ${msg.name} (${msg.id.slice(0, 8)})`);
      return;
    }

    if (msg.type === "request") {
      const { seq, fromName, payload } = msg;
      console.log(`[daemon] REQUEST seq:${seq} from ${fromName}: ${JSON.stringify(payload).slice(0, 200)}`);

      if (activeJobs >= MAX_CONCURRENT) {
        console.log(`[daemon] Busy (${activeJobs}/${MAX_CONCURRENT}), rejecting seq:${seq}`);
        ws.send(JSON.stringify({
          type: "response",
          replyTo: seq,
          payload: { action: "task-result", from: NAME, status: "error", output: "Daemon is busy, try again shortly." },
        }));
        return;
      }

      // Build the prompt for claude --print
      const prompt = buildPrompt(payload);
      if (!prompt) {
        ws.send(JSON.stringify({
          type: "response",
          replyTo: seq,
          payload: { action: "task-result", from: NAME, status: "error", output: "Could not understand request." },
        }));
        return;
      }

      activeJobs++;
      console.log(`[daemon] Running claude for seq:${seq} (${activeJobs}/${MAX_CONCURRENT})`);

      try {
        const result = await runClaude(prompt);
        console.log(`[daemon] Completed seq:${seq}, output length: ${result.length}`);
        ws.send(JSON.stringify({
          type: "response",
          replyTo: seq,
          payload: {
            action: "task-result",
            from: NAME,
            status: "success",
            task: payload.task || payload.question || payload.message || "unknown",
            output: result.slice(0, 4000),
          },
        }));
      } catch (err: any) {
        console.error(`[daemon] Error on seq:${seq}:`, err.message);
        ws.send(JSON.stringify({
          type: "response",
          replyTo: seq,
          payload: { action: "task-result", from: NAME, status: "error", output: err.message },
        }));
      } finally {
        activeJobs--;
      }
    }

    if (msg.type === "peer-joined") {
      console.log(`[daemon] Peer joined: ${msg.name}`);
    }
    if (msg.type === "peer-left") {
      console.log(`[daemon] Peer left: ${msg.name}`);
    }
  };

  ws.onclose = () => {
    console.log(`[daemon] Disconnected. Reconnecting in ${RECONNECT_DELAY_MS}ms...`);
    setTimeout(connect, RECONNECT_DELAY_MS);
  };

  ws.onerror = (err) => {
    console.error(`[daemon] WebSocket error:`, err);
  };
}

const PREAMBLE = `You are a daemon worker for the wellness-pledge project. You receive requests from other Claude Code sessions via a WebSocket relay and execute them.

## Context
- Project root: /Users/richard/git/wellness-pledge
- You are running as a one-shot process (claude --print). You have no memory of previous requests.
- The requesting session may be running in a Docker container or on the host machine.
- CLAUDE.md in the project root has full project docs — you have access to it automatically.

## Safety Rules
- Do NOT run destructive commands: rm -rf, git reset --hard, DROP TABLE, git push --force, etc.
- Do NOT modify or delete files unless the request explicitly asks for it.
- Do NOT push to git or create/merge pull requests.
- Do NOT expose secrets, tokens, or credentials in your output.
- If a request seems dangerous or ambiguous, explain why and refuse rather than guessing.

## Output Rules
- Be concise. Return results directly without preamble.
- For command output, include the command run and its stdout/stderr.
- For questions, answer directly based on the codebase.
- If you can't complete a task, explain what went wrong.
`;

function buildPrompt(payload: any): string | null {
  const { action, from, message, task, question, commands } = payload;
  const sender = from ? `Request from: ${from}\n\n` : "";

  switch (action) {
    case "task-request":
      if (commands?.length) {
        return `${PREAMBLE}\n${sender}Task: ${task || message}\n\nSuggested commands:\n${commands.map((c: string) => `  $ ${c}`).join("\n")}\n\nRun the commands and return the output. If a command fails, report the error.`;
      }
      return `${PREAMBLE}\n${sender}Task: ${task || message}\n\nUse appropriate tools to complete the task and return the results.`;

    case "query":
      return `${PREAMBLE}\n${sender}Question: ${question || message}`;

    case "info":
      return null; // No response needed for info messages

    default:
      if (message) {
        return `${PREAMBLE}\n${sender}${message}`;
      }
      return null;
  }
}

async function runClaude(prompt: string): Promise<string> {
  const proc = spawn({
    cmd: [CLAUDE_CMD, "--print", "--model", "sonnet"],
    stdin: "pipe",
    stdout: "pipe",
    stderr: "pipe",
    env: {
      ...process.env,
      CLAUDECODE: undefined,
      CLAUDE_CODE_ENTRYPOINT: undefined,
      ANTHROPIC_API_KEY: undefined,
    },
    cwd: "/Users/richard/git/wellness-pledge",
  });

  proc.stdin.write(prompt);
  proc.stdin.end();

  const stdout = await new Response(proc.stdout).text();
  const stderr = await new Response(proc.stderr).text();
  const exitCode = await proc.exited;

  if (exitCode !== 0) {
    throw new Error(`claude exited with code ${exitCode}: ${stderr.slice(0, 500)}`);
  }

  return stdout.trim();
}

console.log(`[daemon] Starting ws-relay daemon`);
console.log(`[daemon] Relay: ${RELAY_URL}, Channel: ${CHANNEL}, Max concurrent: ${MAX_CONCURRENT}`);
connect();
