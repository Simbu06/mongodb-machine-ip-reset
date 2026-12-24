# MongoDB Machine IP Reset

> [!WARNING]
> This is a bulk write. Check the target collection and preserve existing assignments before running against a database.

![Reset report with 19 of 25 changed in east and 0 of 14 in west](docs/reset.svg)

### Why can a successful run change zero documents?

The filter matches every document with `status: 0`. If all 14 west documents already have a null assignment, MongoDB reports 14 matches and zero modifications. Yellow marks changed documents. Gray marks matches that needed no change.

```text
// Filter                    Update
{ status: 0 }                { $set: { machineip: null } }
```

The [mocked run](demo.py) checks the filter, update and connection cleanup on two simulated servers.

![Matched versus modified — synthetic demo output](docs/snapshot.svg)

[Read the demo output](docs/output.txt)

## Check the filter without a database

Use Python 3.11 or newer. From the repository root on Linux or macOS, run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
```

For connected runs, copy [`.env.example`](.env.example) to `.env` and supply your own settings. Keep credentials and run data out of Git.

## Before running

Set `MONGO_SERVER_1` through `MONGO_SERVER_4` in `.env`. Check the database and collection constants in [automation.py](automation.py). The current target is `HotelRates_Live.Input`. Preview the scope in each target database with `db.Input.countDocuments({status: 0})`.

**`python automation.py` sets `machineip` to null on every matching document**, including those where the field was absent. Preserve the previous assignments if you may need to restore them.

The worker pool uses up to four threads. Each server gets up to three attempts with a ten-second delay between attempts. Review `logs/machineip_reset.log` for durations and individual failures.
