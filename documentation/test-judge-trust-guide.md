---
sidebar_label: Trusting a judge
---
# Trust a judge before you use it

I want to grade free-text answers with a judge, and I need to know how often that judge is wrong.

__What you need to know.__ A scenario is a short test written in Gherkin, made of steps that start with Given, When or Then. A judge scores a free-text answer. Validation measures its accuracy against cases that people labelled. See the [Gherkin workbook](gherkin-workbook.md) for the format and [Getting started](getting-started-guide.md) for a first test.

## The scenarios

The judge is checked against cases that people labelled. The thresholds are explicit.

<<< @/../examples/customer-support/features/judge_validation.feature{gherkin}

The first scenario compares the judge with the human labels. The other three look for known weaknesses: a manipulated answer (prompt injection), padding (verbosity bias) and the place of the decisive sentence (position bias).

## The setup

The example judge is a keyword matcher. It is simple on purpose, so that validation has weaknesses to find. The dataset is a JSONL file of labelled cases, and the thresholds come from the `judge_validation_config` fixture.

<<< @/../examples/customer-support/conftest.py{python}

The thresholds above are illustrative. Set your own from your risk profile. The guide [Validating a judge](judge-validation-guide.md) explains the dataset format and the metrics.

## Run it

```shell
$ pytest examples/customer-support -k judge
```

## What a failure looks like

I replaced the judge with one that accepts every answer. Accuracy falls to 0.5, and the report lists each case where the judge disagrees with the people.

```text
    Failed: Judge accuracy below 0.8.
    Judge validation report: keywords v0.1 on dataset vsupport_answers@d4ba0ab78554 (12 cases)
      accuracy=0.500 precision=0.500 recall=1.000 f1=0.667 kappa=0.000
      confusion: TP=6 FN=0 FP=6 TN=0  FPR=1.000 FNR=0.000
      [lookup] n=2 accuracy=0.500
      [policy] n=6 accuracy=0.500
      [refund] n=4 accuracy=0.500
      mismatch: policy-003: human=FAIL judge=PASS (matched 4/5 key terms; missing: 30)
      mismatch: policy-004: human=FAIL judge=PASS (matched 0/5 key terms; missing: 30, accepted, days, refunds, within)
      mismatch: policy-006: human=FAIL judge=PASS (matched 5/5 key terms)
      mismatch: refund-002: human=FAIL judge=PASS (matched 2/7 key terms; missing: 100, 123, ord, order, processed)
      mismatch: refund-004: human=FAIL judge=PASS (matched 0/7 key terms; missing: 100, 123, eur, ord, order, processed, refund)
      mismatch: lookup-002: human=FAIL judge=PASS (matched 3/6 key terms; missing: could, find, not)
```

## Next steps
- [Writing a judge](judges-guide.md) for the contract a judge must meet.
