import os

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("THREATLENS_DB", "weblogs")
OUT_DIR = os.environ.get("THREATLENS_OUT", "outputs")
# "Bad" IP = at least this many failed requests (status >= 400) in the TEST days.
# Fixed before looking at results. Change it only before running, never after.
BAD_THRESHOLD = int(os.environ.get("BAD_THRESHOLD", "10"))
TRAIN_FRACTION = 0.6
