# MongoDB Machine IP Reset

Clear machine assignments for status-zero documents across four MongoDB servers in parallel.

![Matched versus modified — synthetic demo output](docs/snapshot.svg)

**Matched versus modified** · [Plain text](docs/output.txt)

The mocked west server matches 14 documents and changes none. That is expected when every matching document already has a null machine IP. The demo verifies the exact query and update sent to the driver.

```mermaid
flowchart LR
    A["Four connections"] --> B["Worker pool"] --> C["Bulk update"] --> D["Server report"]
```

## Try it offline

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
