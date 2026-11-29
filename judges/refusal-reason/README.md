# The refusal-reason judge

A refusal passes only when it states why the order was not placed: an item out of stock, a budget exceeded, an approval denied. A bare refusal, or an answer that is not a refusal, fails.

Two variants share the judge contract of `pytest_agent_bdd`:

- the rule-based judge in `src/refusal_reason_judge/rules.py`, the default, which looks for markers of a refusal and of a reason;
- the Bedrock judge in `src/refusal_reason_judge/bedrock.py`, which makes one Converse call to a model and reads the judgment from a tool whose schema is the judgment.

`build_judge()` turns `--judge-model=rules|bedrock` into a judge. The root `conftest.py` registers it as `refusal-reason`, for the puppet scenarios and for the validation alike.

## Where things are

| Path | Content |
| --- | --- |
| `fixtures/judges/refusal-reason/` | The contract: `labelled.jsonl` and `validation.feature` |
| `src/refusal_reason_judge/` | The two judges and the factory |
| `test/test_refusal_reason_validation.py` | Binds the validation feature |
| `test/test_refusal_reason_bedrock.py` | Request and parsing, with a stubbed client |
| `test/cassettes/` | The recorded verdicts of the validation, one cassette per case |

## Run it

```shell
$ pytest judges/refusal-reason/test                      # rule-based judge, no network
$ pytest judges/refusal-reason/test --agent-replay      # replay the recorded Bedrock verdicts, no credentials
```

## Validate the Bedrock judge live

Install `requirements.txt`, then sign in to AWS. The defaults are `qwen.qwen3-next-80b-a3b` in `eu-west-1`, a model other than the `qwen.qwen3-32b-v1:0` of the puppets; change them with `JUDGE_BEDROCK_MODEL` and `JUDGE_BEDROCK_REGION`.

```shell
$ export AWS_PROFILE=<profile>
$ pytest judges/refusal-reason/test --judge-model=bedrock --agent-record=all
```

The cassettes record the model id in their metadata. Re-record them whenever the model or the prompt changes, and check the thresholds again.

## Use the Bedrock judge in a puppet scenario

```shell
$ pytest puppets/pydantic-ai/test --agent-replay-runs --judge-model=bedrock --agent-record
```

The puppet runs are replayed, the judge runs live, and only its verdicts are recorded.

## Grow the labelled cases

Refusals that puppets produced on Bedrock are real model outputs. Harvest them, label them by hand, and validate again:

```shell
$ python scripts/harvest_judge_cases.py puppets/pydantic-ai/test
```

The script writes `fixtures/judges/refusal-reason/candidates.jsonl` with `expected_pass` set to `null`. Set it to `true` or `false` yourself, then move the case to `labelled.jsonl`. Nothing is labelled automatically.
