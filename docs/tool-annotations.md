# MCP tool behavior annotations

Each published tool carries all four explicit boolean hints. Both HTTP and stdio discover the same schema. These hints help clients describe operations; they do not authorize a call, enforce access controls, or prove safety. Existing token roles and handler checks remain authoritative.

| Tools | readOnlyHint | destructiveHint | idempotentHint | openWorldHint |
| --- | --- | --- | --- | --- |
| read, status, export, connections | true | false | true | false |
| message, task, artifact, agent | false | false | false | false |
| transition, assign, revoke, stop | false | true | true | false |
| run | false | true | false | true |

Read operations inspect a closed room dataset. Append operations create records or invite credentials; repeating them creates additional records or credentials. Transition and assignment modify existing state with version checks: replaying the same version cannot apply another change, although it can return an error. Revocation removes access and is safe to repeat for the same ID. Stop changes the active run's cancellation state; repeated stop requests do not append records or cancel additional steps beyond that request's scope.

Run replaces the previous last-run status/control state, appends workflow records and interacts with the separately running local Ollama model service, so its open-world hint is conservative. It is not an arbitrary shell/file/network tool. Its manager-only permission and three-call bound remain unchanged.

`agent` is additive in the room database, but granting management is a sensitive access decision. Its description explains delegation. A non-destructive hint does not mean a client should approve that delegation automatically. No tool annotation disables host confirmation or server-side authorization.

The M8ven public listing reviewed commit 1541e97 and suggested adding these hints to 13 tools. At that snapshot the public page described grade C as Emerging with no concerning findings, and displayed Verified Publisher / Live Monitored. Those are the directory's statements about its own assessment, not an independent audit performed by this project. No grade increase is promised by adding metadata.
