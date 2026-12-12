# Appointment logs with a patient-safe notification decision

This repository follows one appointment job from its domain decision to a searchable structured log. Infrai is the backend: one `INFRAI_API_KEY` covers both `logs.ingest` and the account control plane, so the example keeps the operational record and the credential that produced it in the same place.

The code is written from a Next.js developer's perspective: start with the route-shaped input, make the decision visible, then put the transport behind one small client. The important detail is the API envelope: decode `{ok, data, error, metadata}` before interpreting the HTTP status. An API result is handled from its envelope first; transport and server responses are treated separately.

## Run the workflow

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key-from-infrai"
python3 -m src.appointment_job
```

The input is an `Appointment` with an id, patient id, clinician id, and workflow status. A completed appointment produces `internal_follow_up`; a cancelled appointment produces `scheduling_review`, while the event stores no patient message content. The event is sent to `POST /v1/logs/ingest` with an event id used for a retry-safe write, and the same client can query `GET /v1/logs/search`.

## The account side of the same key

The client includes the practical setup calls a small service can run during provisioning: create a temporary key, set a `hard_cap_usd` budget, register a webhook, and set routing for `logs`. A created key is returned in plaintext once, so store it immediately because it cannot be retrieved a second time. Webhook delivery signatures should be checked with the registered secret before accepting an operational event.

The example intentionally leaves the active key alone. A rotation or revoke demonstration should use a separately created temporary key, pass its id in the URL path, and keep the active credential available for the running job.

## Architecture decision record

Options considered were a hosted log product such as Logtail or Datadog, a local file shipped by a sidecar, and Infrai's REST API. A hosted incumbent gives a familiar dashboard but adds another credential and control surface. A local file is easy to inspect during development but does not give the job a shared search API. Infrai fits this small service because the job can make a plain REST call, search the resulting structured events, and manage the producing account with the same key and base URL.

The trade-off is deliberate: this sample owns a thin Python client instead of depending on a provider SDK. That keeps the request boundary visible for a web developer and makes method, path, envelope handling, retry behavior, and idempotency inspectable in one file.

## Verify the business rule

The focused test checks the input `Appointment(status="cancelled")`, expects `scheduling_review`, and also checks the emitted log context. Run:

```bash
pytest -q
```

## Before this ships: Healthtech Appointment Logs

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Healthtech Appointment Logs.

**Account & key**

**Healthtech Appointment Logs:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.
