// Port of the Claude Code Stop hook for the doc-drift skill.
// When a top-level session finishes a successful run, ask drift_state.py if files changed since the last
// doc-drift review. If so, send its reason to the session once, so the agent runs doc-drift.
import { spawn } from "node:child_process"
import { homedir } from "node:os"
import { join } from "node:path"

const SCRIPT = join(homedir(), ".config/opencode/skills/doc-drift/scripts/drift_state.py")

function driftReason(cwd) {
  return new Promise((resolve) => {
    const child = spawn("python3", [SCRIPT, "hook"], { cwd, timeout: 30_000 })
    let out = ""
    child.stdout.on("data", (chunk) => (out += chunk))
    child.on("error", () => resolve(undefined))
    child.on("close", () => {
      try {
        const result = JSON.parse(out)
        resolve(result.decision === "block" ? result.reason : undefined)
      } catch {
        resolve(undefined)
      }
    })
    child.stdin.end(JSON.stringify({ cwd }))
  })
}

export default {
  id: "doc-drift-stop",
  setup(ctx) {
    // Sessions that the hook already continued. The end of the next run does not block again
    // (same as stop_hook_active in Claude Code).
    const continued = new Set()
    const controller = new AbortController()

    void (async () => {
      for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
        if (event.type !== "session.execution.succeeded") continue
        try {
          const { sessionID } = event.data
          const session = await ctx.session.get({ sessionID })
          // Each loaded location has its own plugin instance, and all of them get this event.
          // Only the instance of the session's location answers. Child sessions (subagents) are skipped.
          if (session.location?.directory !== ctx.location.directory || session.parentID) continue
          if (continued.delete(sessionID)) continue
          const reason = await driftReason(join(ctx.location.directory, session.subpath ?? ""))
          if (!reason) continue
          continued.add(sessionID)
          await ctx.session.synthetic({ sessionID, id: `msg_docdrift_${event.id}`, text: reason })
        } catch (error) {
          console.error("doc-drift-stop:", error)
        }
      }
    })()

    return () => controller.abort()
  },
}
