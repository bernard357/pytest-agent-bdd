# Post a nightly digest of replay results (#41)

State: CLOSED

Now that replays run in CI without credentials, post one digest per night with the pass
count, the fail count and the frameworks involved. A failure must name its scenario so the
team knows where to look. Do not put tool arguments in the digest: cassettes can hold
customer data.

The digest goes to the team channel, not into the repository. One run, one message.

## Definition of done

- [x] Post the digest to the team channel
- [x] Include pass and fail counts
- [x] Name the framework and the failing scenario
- [ ] Add a link to the failing cassette
