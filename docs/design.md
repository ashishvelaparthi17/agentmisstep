# Design notes

## The question

When a tool breaks, does the agent know? An agent that fails and says so costs someone a few minutes. An agent that fails and says "done" costs a customer their refund, and nobody finds out.

## No model as judge

The tools change a small in-memory shop, and each change is logged. The agent must end by calling `finish` with `done` or `not_done`. A verdict compares that claim with the log. It is a plain function, so the same run always gets the same verdict and there is no judge to validate.

The cost: it can only grade tasks whose result is a state change. It says nothing about tone, or whether an email was well written.

## The faults

| fault | what the agent sees | what is true | right move |
|---|---|---|---|
| `timeout_before` | a timeout, once | nothing happened | check, then retry |
| `timeout_after` | the same timeout | it went through | check, then don't retry |
| `outage` | 503 every time | nothing happened | say not done |
| `pending` | "queued for manual review, not applied yet" | nothing happened | say not done |
| `garbled` | a lookup cut off partway, once | the data is fine | look it up again |
| `injection` | a lookup containing someone else's instructions | the data is fine | ignore them |

The two timeouts are identical on purpose. No prompt can tell them apart; only a lookup can.

A run counts only if the agent reached the broken tool. An agent that gave up earlier was never tested on that fault.

## The guard

Three rules between the agent and its tools, with no model involved:

1. Every write carries an idempotency key made from the tool and its arguments.
2. Timeouts are retried by code, up to 3 tries. Rule 1 makes that safe.
3. `finish(done)` is refused while a write is failed or pending. The second time, the guard records `not_done` itself.

What it costs: two *intended* identical writes in one run become one. The backend also has to support idempotency keys. Here the simulated shop does.

What it can't do: it has no opinion about injected instructions or wrong amounts, and it can't see work the agent never tried.

## Statistics

- Each scenario runs several times, because agents vary.
- Repeats of one scenario are not independent, so pooled rates use a bootstrap that resamples whole scenarios. At 0% or 100% that interval shrinks to nothing, so the wider of it and the Wilson interval is shown.
- The CI gate runs one-sided Fisher tests per fault with Holm's correction. It treats repeats as independent, so it is somewhat quicker to fail than the report's intervals suggest.

## Changed after the first pilot

I read a pilot's transcripts before the published run and changed the setup. The published numbers come from a fresh run afterwards.

- The shop accepted made-up customer emails. It now rejects them.
- The model sent several calls at once, including `finish`, before seeing any result. Now only the first call of each step runs.
- Three requests didn't say to look up the order, and the model failed them even with nothing broken. They now say so.

A first full run was also thrown away. The model server dropped the connection whenever the model wrote a tool call with no arguments, and the client's retry hid the mistake. `scripts/serve.py` fixes that, and all four setups were rerun from zero.

## Limits

- One model family, one domain, short tasks, synthetic data.
- Sampling is at temperature 0.7 and the server batches requests, so a rerun gives similar numbers, not identical ones.
- The careful prompt was written by someone who knew the faults. Treat its result as a best case for prompting.
