# Offline CI

Every night the replay job runs each agent test from its cassette, without credentials. It
counts passing and failing scenarios per framework and posts a digest to the team channel.
A failure names the framework and the scenario; the digest never includes tool arguments,
because cassettes can hold customer data.

The old `docs/` page kept the replay command under `docs/guides/record-replay.md`; it now
lives in `documentation/guides/record-replay.md`. Quote the old path when a source uses it,
but write the current path into any drafted artefact.
