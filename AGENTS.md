# Working on Worldwright

- Before designing or implementing a new feature, check how others solve that specific problem. Revisit a relevant project in the [research survey](docs/research/survey.md) or do a focused search for prior work. In the feature's existing notes, link the source and record what it solves, what Worldwright can use, and what still needs an experiment. An earlier finding that answers the question is sufficient.

- Read the [project brief](docs/project-brief.md) and [open questions](docs/open-questions.md) before turning a proposal into a requirement. The first approved implementation increment is the [offline regional atlas](docs/regional-atlas.md). Keep further milestones subject to creator review.
- Keep world generation offline and independent of renderers, game engines, and player knowledge. Keep changes inside Worldwright. Public documentation may describe integration boundaries using publicly shareable information.
- Keep research observations, source descriptions, and untested proposals distinguishable. Record the revision, parameters, environment, and output needed to repeat an experiment. Preserve representative failures alongside attractive results.
- Keep exploratory code small. Add tests where they protect a consequential assumption. Seek creator approval for major architectural commitments or a project license.
- Keep private project details, credentials, personal information, and unlicensed third-party assets out of this public repository. Record upstream licenses and dependencies when evaluating reuse.

## Future live Unreal Editor tasks

For a task that needs the live editor, call the global Unreal MCP `list_toolsets` with the absolute path to the intended `.uproject` as `project`. The first call starts a closed editor and connects to that project. Use the same path for `describe_toolset` and `call_tool`. After a normal close, the next call can reopen it. Automatic launch uses the project's Epic Games Launcher engine association on Windows.

The bridge verifies which project owns the listener at `127.0.0.1:8000`. If the intended editor is already running without MCP, run `ModelContextProtocol.StartServer 8000` in its console. If disabled, enable **Unreal MCP** and the required toolsets in Plugins and restart the editor. Keep **Enable Tool Search** enabled. Research and the regional atlas run without an editor.
