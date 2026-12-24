import os
import time
import logging
from logging.handlers import RotatingFileHandler
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from pymongo import MongoClient
from dotenv import load_dotenv


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "machineip_reset.log")

DATABASE_NAME = "HotelRates_Live"
COLLECTION_NAME = "Input"

MAX_WORKERS = 4

# MongoDB retry configuration
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 10

# MongoDB timeout configuration
SERVER_SELECTION_TIMEOUT_MS = 10000
CONNECT_TIMEOUT_MS = 10000
SOCKET_TIMEOUT_MS = 30000


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv(
    os.path.join(BASE_DIR, ".env")
)


# ============================================================
# MONGODB SERVERS
# ============================================================

MONGO_SERVERS = {
    "server1": os.getenv("MONGO_SERVER_1"),
    "server2": os.getenv("MONGO_SERVER_2"),
    "server3": os.getenv("MONGO_SERVER_3"),
    "server4": os.getenv("MONGO_SERVER_4"),
}


# ============================================================
# LOGGING
# ============================================================

os.makedirs(LOG_DIR, exist_ok=True)

logger = logging.getLogger("mongo_machineip_reset")
logger.setLevel(logging.INFO)

logger.handlers.clear()


# ------------------------------------------------------------
# FILE LOGGER
# ------------------------------------------------------------

file_formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s"
)

file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=10 * 1024 * 1024,
    backupCount=5
)

file_handler.setFormatter(file_formatter)

logger.addHandler(file_handler)


# ------------------------------------------------------------
# CONSOLE
# ------------------------------------------------------------

def console(message):

    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] {message}",
        flush=True
    )


# ============================================================
# VALIDATE CONFIGURATION
# ============================================================

def validate_configuration():

    logger.info("Validating configuration...")

    missing_servers = []

    for server_name, connection_string in MONGO_SERVERS.items():

        if not connection_string:
            missing_servers.append(server_name)

    if missing_servers:

        raise RuntimeError(
            f"Missing MongoDB connection strings: "
            f"{', '.join(missing_servers)}"
        )

    logger.info(
        f"MongoDB servers configured: "
        f"{len(MONGO_SERVERS)}"
    )


# ============================================================
# PROCESS ONE MONGO SERVER
# ============================================================

def reset_machine_ip(server_name, connection_string):

    start_time = time.time()

    logger.info(
        f"[{server_name}] Starting MongoDB operation"
    )

    client = None

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            client = MongoClient(
                connection_string,
                serverSelectionTimeoutMS=SERVER_SELECTION_TIMEOUT_MS,
                connectTimeoutMS=CONNECT_TIMEOUT_MS,
                socketTimeoutMS=SOCKET_TIMEOUT_MS,
                retryWrites=True
            )

            client.admin.command("ping")

            db = client[DATABASE_NAME]
            collection = db[COLLECTION_NAME]

            result = collection.update_many(
                {"status": 0},
                {
                    "$set": {
                        "machineip": None
                    }
                }
            )

            duration = time.time() - start_time

            # Detailed file log
            logger.info(
                f"[{server_name}] SUCCESS | "
                f"matched={result.matched_count} | "
                f"modified={result.modified_count} | "
                f"duration={duration:.2f}s"
            )

            # Minimal screen output
            console(
                f"{server_name:<7} OK | "
                f"matched: {result.matched_count:,} | "
                f"modified: {result.modified_count:,}"
            )

            return {
                "server": server_name,
                "success": True,
                "matched": result.matched_count,
                "modified": result.modified_count,
                "duration": duration
            }

        except Exception as e:

            logger.error(
                f"[{server_name}] "
                f"Attempt {attempt}/{MAX_RETRIES} failed | "
                f"{type(e).__name__}: {e}"
            )

            if attempt < MAX_RETRIES:

                logger.info(
                    f"[{server_name}] Retrying..."
                )

                time.sleep(RETRY_DELAY_SECONDS)

            else:

                duration = time.time() - start_time

                console(
                    f"{server_name:<7} FAILED | "
                    f"{type(e).__name__}"
                )

                return {
                    "server": server_name,
                    "success": False,
                    "matched": 0,
                    "modified": 0,
                    "duration": duration,
                    "error": str(e)
                }

        finally:

            if client:

                client.close()
                client = None


# ============================================================
# RUN ALL SERVERS IN PARALLEL
# ============================================================

def run_all_servers():

    console("")
    console("MongoDB Machine IP Reset")
    console("-" * 55)

    validate_configuration()

    overall_start = time.time()

    results = []

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:

        futures = {}

        for server_name, connection_string in MONGO_SERVERS.items():

            future = executor.submit(
                reset_machine_ip,
                server_name,
                connection_string
            )

            futures[future] = server_name

        for future in as_completed(futures):

            server_name = futures[future]

            try:

                result = future.result()

                results.append(result)

            except Exception as e:

                logger.exception(
                    f"[{server_name}] Unexpected worker error: {e}"
                )

                console(
                    f"{server_name:<7} FAILED | unexpected error"
                )

                results.append({
                    "server": server_name,
                    "success": False,
                    "matched": 0,
                    "modified": 0
                })

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    total_matched = sum(
        result.get("matched", 0)
        for result in results
    )

    total_modified = sum(
        result.get("modified", 0)
        for result in results
    )

    successful_servers = sum(
        1
        for result in results
        if result.get("success")
    )

    failed_servers = len(results) - successful_servers

    overall_duration = time.time() - overall_start

    console("-" * 55)

    console(
        f"DONE | "
        f"{successful_servers}/4 servers | "
        f"modified: {total_modified:,} | "
        f"{overall_duration:.2f}s"
    )

    console("")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    try:

        run_all_servers()

    except Exception as e:

        logger.exception(
            f"FATAL ERROR: {e}"
        )

        raise
