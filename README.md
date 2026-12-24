# Grounded or Not

Check a short English customer support answer against a policy. Each claim gets
a verdict, a reason, and a source line when one is relevant. The checker runs
offline with the Python standard library. No install or API key is needed.

## Try it

From this directory, run the mixed example with Python 3.9 or later.

```sh
python3 checker.py examples/policy.txt examples/mixed.txt
```

The command prints a JSON array. Here is how to read the two results.

| Claim | Verdict | Policy comparison |
| --- | --- | --- |
| Unused tickets are refundable within 14 days of purchase | supported | Line 1 states the same deadline and condition. |
| Booking fees are refundable | unsupported | Line 2 says booking fees are **not** refundable. |

Replace the two paths with your own UTF-8 text files, policy first. For best
results, put one complete policy statement per line. A successful check exits
with code 0 even if some claims lack support. Missing files and empty inputs
produce an error and exit code 2.

## Examples and tests

All three answers use [the same policy](examples/policy.txt).

| Answer file | Expected results in order | What it checks |
| --- | --- | --- |
| [supported.txt](examples/supported.txt) | supported, supported | Two common paraphrases |
| [unsupported.txt](examples/unsupported.txt) | unsupported, unsupported | A deadline borrowed from a different rule and an unrelated parking benefit |
| [mixed.txt](examples/mixed.txt) | supported, unsupported | Two claims in one sentence, one with reversed meaning |

```sh
python3 -m unittest -v
```

## How the checker decides

1. Split both inputs on line breaks, sentence boundaries, semicolons, and
   selected conjunctions. Keep the original policy line numbers.
2. Normalize case, contractions, and a small list of equivalent phrases such
   as “eligible for a refund” and “refundable”. Keep word order, conditions,
   negation, amounts, and units.
3. Compare each claim with individual policy statements. An exact normalized
   match earns `supported` and an `evidence` citation. This prevents the
   five-day processing time on line 3 from justifying a five-day return window.
4. Otherwise return `unsupported`, meaning the checker could not verify the
   claim. SequenceMatcher ranks statements with shared content words for
   review. A `closest_match` helps explain a mismatch and never grants support.
   Unrelated claims can have no citation.

## Where it fails

The checker is conservative. “You have two weeks to return unused tickets”
can be correct yet fail because the rules don't convert weeks into days.
It can also miss context. A section heading such as “Premium customers only”
can restrict a rule on the next line, but the checker reads each line independently.
Compound sentences with a shared subject may stay together as one claim.

With more time, I would carry section conditions into each rule and add paired
tests where the same benefit applies to one customer tier and not another.

## Browser demo and coverage checks

[Open the interactive checker](https://dgexplores.github.io/grounded-or-not/).
The browser loads Pyodide from jsDelivr and runs the same Python module in
a worker. Input stays in the browser. The CLI works fully offline.

To require the first and third policy statements, run

```sh
python3 checker.py examples/policy.txt examples/mixed.txt --require 1 3
```

The report contains the claim verdicts and a separate list of missing
statements. Line 3 is missing in this example. Number lines starting at 1,
including blank lines. Only explicitly selected lines are required.
